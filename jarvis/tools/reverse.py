import ast
import asyncio
import hashlib
import marshal
import math
import re
import sqlite3
import struct
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from . import text, tool
from .common import clip, fetch, inside_workspace, locate

LANGUAGES = {
    ".py": "python", ".js": "javascript", ".mjs": "javascript", ".jsx": "javascript", ".ts": "typescript",
    ".tsx": "typescript", ".java": "java", ".kt": "kotlin", ".c": "c", ".h": "c", ".cpp": "c++", ".hpp": "c++",
    ".cs": "c#", ".go": "go", ".rs": "rust", ".rb": "ruby", ".php": "php", ".swift": "swift", ".lua": "lua",
    ".dart": "dart", ".sh": "shell", ".ps1": "powershell", ".html": "html", ".css": "css", ".json": "json",
    ".gd": "gdscript", ".vue": "vue", ".svelte": "svelte",
}
MARKERS = {
    "package.json": "Node.js", "requirements.txt": "Python", "pyproject.toml": "Python", "Cargo.toml": "Rust",
    "go.mod": "Go", "pom.xml": "Java (Maven)", "build.gradle": "Gradle", "build.gradle.kts": "Gradle",
    "pubspec.yaml": "Flutter/Dart", "CMakeLists.txt": "C/C++ (CMake)", "project.godot": "Godot",
    "Dockerfile": "Docker", "composer.json": "PHP", "Gemfile": "Ruby", ".uproject": "Unreal Engine",
}
STACK = {
    "React": r"react-dom|__REACT|data-reactroot|react\.production",
    "Next.js": r"_next/static|__NEXT_DATA__",
    "Vue": r"__vue|data-v-[0-9a-f]{6}|vue\.runtime",
    "Nuxt": r"__NUXT__|/_nuxt/",
    "Angular": r"ng-version|ɵcmp",
    "Svelte": r"svelte-[a-z0-9]{5,}|__svelte",
    "jQuery": r"jquery[.-]",
    "Bootstrap": r"bootstrap(\.min)?\.(css|js)",
    "Tailwind CSS": r"tailwind|--tw-",
    "WordPress": r"wp-content|wp-includes",
    "Shopify": r"cdn\.shopify\.com",
    "Firebase": r"firebaseio\.com|firebaseapp\.com",
    "Supabase": r"supabase\.co",
    "Google Analytics": r"googletagmanager|gtag\(",
    "Three.js": r"three(\.module)?(\.min)?\.js|THREE\.WebGLRenderer",
}
URL_RX = re.compile(r"https?://[^\s\"'<>\\)\]}`]{4,}")
ROUTE_RX = [
    re.compile(r"""["'`](/(?:api|v\d+|graphql|rest|auth|ajax)[/?][^"'`\s]{0,160})["'`]"""),
    re.compile(r"""fetch\(\s*["'`]([^"'`]{3,200})["'`]"""),
    re.compile(r"""axios\.(?:get|post|put|delete|patch)\(\s*["'`]([^"'`]{3,200})["'`]"""),
    re.compile(r"""(wss?://[^\s"'`<>\\]{4,200})"""),
]
ASCII_RX = re.compile(rb"[\x20-\x7e]{6,}")
WIDE_RX = re.compile(rb"(?:[\x20-\x7e]\x00){6,}")


def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    total = len(data)
    return round(-sum(n / total * math.log2(n / total) for n in Counter(data).values()), 2)


def digests(path: Path) -> dict:
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
            md5.update(block)
    return {"sha256": sha.hexdigest(), "md5": md5.hexdigest()}


def kind_of(head: bytes, suffix: str) -> str:
    signatures = [
        (b"MZ", "pe"), (b"\x7fELF", "elf"), (b"PK\x03\x04", "zip"), (b"%PDF", "pdf"),
        (b"SQLite format 3\x00", "sqlite"), (b"\x1f\x8b", "gzip"), (b"\x89PNG", "png"), (b"dex\n", "dex"),
    ]
    for magic, label in signatures:
        if head.startswith(magic):
            return label
    if head[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        return "macho"
    if suffix == ".pyc":
        return "pyc"
    if b"\x00" in head[:8192]:
        return "binary"
    try:
        head[:65536].decode("utf-8")
        return "text"
    except UnicodeDecodeError:
        return "binary"


def strings(data: bytes) -> dict:
    found = [m.group().decode("ascii") for m in ASCII_RX.finditer(data)]
    found += [m.group().decode("utf-16le", "ignore") for m in WIDE_RX.finditer(data)]
    joined = "\n".join(found)
    return {
        "count": len(found),
        "urls": sorted(set(URL_RX.findall(joined)))[:30],
        "emails": sorted(set(re.findall(r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b", joined)))[:10],
        "interesting": [s for s, _ in Counter(s for s in found if 8 <= len(s) <= 100 and " " in s).most_common(40)],
    }


def pe_report(path: Path, data: bytes) -> dict:
    try:
        import pefile
    except ImportError:
        pefile = None
    if pefile:
        image = pefile.PE(str(path))
        imports = {
            entry.dll.decode(errors="replace"): [i.name.decode(errors="replace") for i in entry.imports if i.name][:20]
            for entry in getattr(image, "DIRECTORY_ENTRY_IMPORT", [])[:25]
        }
        return {
            "machine": hex(image.FILE_HEADER.Machine),
            "entry": hex(image.OPTIONAL_HEADER.AddressOfEntryPoint),
            "dotnet": bool(image.OPTIONAL_HEADER.DATA_DIRECTORY[14].VirtualAddress),
            "sections": [
                {"name": s.Name.rstrip(b"\0").decode(errors="replace"), "size": s.SizeOfRawData, "entropy": round(s.get_entropy(), 2)}
                for s in image.sections
            ],
            "imports": imports,
        }
    offset = struct.unpack_from("<I", data, 0x3C)[0] if len(data) > 0x40 else 0
    if data[offset:offset + 4] != b"PE\0\0":
        return {}
    machine, sections, stamp = struct.unpack_from("<HHI", data, offset + 4)
    return {"machine": hex(machine), "sections": sections, "timestamp": stamp, "hint": "Ayrıntı için: pip install pefile"}


def elf_report(data: bytes) -> dict:
    order = "<" if data[5] == 1 else ">"
    kinds = {1: "relocatable", 2: "executable", 3: "shared object", 4: "core"}
    return {"bits": 64 if data[4] == 2 else 32, "endian": "little" if order == "<" else "big",
            "type": kinds.get(struct.unpack_from(order + "H", data, 16)[0], "unknown")}


def archive_report(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        report = {"entries": len(names), "files": names[:80]}
        if "AndroidManifest.xml" in names:
            report["kind"] = "Android APK"
            report["dex"] = [n for n in names if n.endswith(".dex")]
            report["native_libs"] = sorted({n.split("/")[1] for n in names if n.startswith("lib/") and n.count("/") > 1})
            report["engine"] = "Unity" if any("libunity" in n for n in names) else "Flutter" if any("libflutter" in n for n in names) else \
                "React Native" if any("index.android.bundle" in n for n in names) else "native/Kotlin"
        elif "META-INF/MANIFEST.MF" in names:
            report["kind"] = "Java JAR"
            report["manifest"] = clip(archive.read("META-INF/MANIFEST.MF").decode("utf-8", "replace"), 800)
        elif any(n.startswith("word/") for n in names):
            report["kind"] = "Word belgesi"
        elif any(n.endswith("manifest.json") for n in names):
            report["kind"] = "Tarayıcı eklentisi / web paketi"
            manifest = next(n for n in names if n.endswith("manifest.json"))
            report["manifest"] = clip(archive.read(manifest).decode("utf-8", "replace"), 1500)
    return report


def bytecode_report(path: Path) -> dict:
    code = marshal.loads(path.read_bytes()[16:])
    functions, literals = [], []

    def walk(block):
        functions.append(block.co_name)
        for item in block.co_consts:
            if isinstance(item, str) and len(item) > 3:
                literals.append(item)
            elif hasattr(item, "co_code"):
                walk(item)

    walk(code)
    return {"functions": functions[:80], "names": list(code.co_names)[:80], "strings": literals[:60]}


def database_report(path: Path) -> dict:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = connection.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
        return {"tables": [
            {"table": name, "rows": connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0], "schema": clip(sql or "", 400)}
            for name, sql in tables[:30]
        ]}
    finally:
        connection.close()


def outline(source: str, language: str) -> dict:
    if language == "python":
        try:
            tree = ast.parse(source)
        except SyntaxError:
            tree = None
        if tree:
            imports, classes, functions = set(), [], []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.update(a.name for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module)
                elif isinstance(node, ast.ClassDef):
                    classes.append({"name": node.name, "methods": [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))][:30]})
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append(f"{node.name}({', '.join(a.arg for a in node.args.args)})")
            return {"imports": sorted(imports), "classes": classes[:30], "functions": functions[:60]}
    names = re.findall(r"(?:function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>|\bdef\s+(\w+)|\bfunc\s+(\w+)|\bfn\s+(\w+)|\bfun\s+(\w+))", source)
    imports = re.findall(r"""(?:from\s+['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]|#include\s*[<"]([^>"]+)[>"]|^\s*using\s+([\w.]+);|^\s*import\s+([\w.]+))""", source, re.M)
    return {
        "functions": [next(g for g in group if g) for group in names][:80],
        "classes": re.findall(r"\b(?:class|struct|interface)\s+(\w+)", source)[:40],
        "imports": sorted({next(g for g in group if g) for group in imports})[:50],
    }


def file_report(path: Path) -> dict:
    with path.open("rb") as stream:
        head = stream.read(1 << 20)
    kind = kind_of(head, path.suffix.lower())
    report = {"path": str(path), "size": path.stat().st_size, "type": kind, "entropy": entropy(head), **digests(path)}
    if kind in ("pe", "elf", "macho", "binary") and report["entropy"] > 7.4:
        report["note"] = "Entropi çok yüksek: dosya sıkıştırılmış ya da paketlenmiş olabilir"
    if kind == "text":
        source = path.read_text(encoding="utf-8", errors="replace")
        language = LANGUAGES.get(path.suffix.lower(), "text")
        report.update(language=language, lines=source.count("\n") + 1, outline=outline(source, language),
                      urls=sorted(set(URL_RX.findall(source)))[:30], preview=clip(source, 2500))
        return report
    handlers = {
        "pe": lambda: pe_report(path, head),
        "elf": lambda: elf_report(head),
        "zip": lambda: archive_report(path),
        "pyc": lambda: bytecode_report(path),
        "sqlite": lambda: database_report(path),
    }
    if kind in handlers:
        try:
            report[kind] = handlers[kind]()
        except Exception as exc:
            report[f"{kind}_error"] = str(exc)
    if kind not in ("sqlite", "png"):
        with path.open("rb") as stream:
            report["strings"] = strings(stream.read(8 << 20))
    return report


def folder_report(root: Path) -> dict:
    counts, sizes, stack, entries = Counter(), Counter(), set(), []
    skip = {".git", "node_modules", "__pycache__", ".venv", "venv", "build", "dist", "Intermediate", "Binaries", ".gradle"}
    for item in root.rglob("*"):
        if any(part in skip for part in item.relative_to(root).parts):
            continue
        if item.is_file():
            language = LANGUAGES.get(item.suffix.lower())
            if language:
                counts[language] += 1
                sizes[language] += item.stat().st_size
            label = MARKERS.get(item.name) or MARKERS.get(item.suffix)
            if label:
                stack.add(label)
            if len(entries) < 120:
                entries.append(str(item.relative_to(root)))
    readme = next((p for p in root.iterdir() if p.name.lower().startswith("readme")), None)
    return {
        "path": str(root),
        "stack": sorted(stack),
        "languages": [{"language": lang, "files": n, "kb": round(sizes[lang] / 1024)} for lang, n in counts.most_common(10)],
        "tree": entries,
        "readme": clip(readme.read_text(encoding="utf-8", errors="replace"), 2000) if readme else "",
    }


def routes(source: str) -> list:
    found = []
    for pattern in ROUTE_RX:
        found += pattern.findall(source)
    return found


async def site_report(url: str) -> dict:
    response = await fetch(url)
    page = response.text
    soup = BeautifulSoup(page, "html.parser")
    base = str(response.url)
    scripts = [urljoin(base, s["src"]) for s in soup.find_all("script", src=True)]
    styles = [urljoin(base, l["href"]) for l in soup.find_all("link", href=True) if "stylesheet" in (l.get("rel") or [])]
    corpus, css, endpoints = page, "", routes(page)
    for address in scripts[:6]:
        try:
            body = (await fetch(address)).text[:800_000]
        except Exception:
            continue
        corpus += "\n" + body
        endpoints += routes(body)
    for address in styles[:4]:
        try:
            css += (await fetch(address)).text[:400_000]
        except Exception:
            continue
    css += "".join(tag.get_text() for tag in soup.find_all("style"))
    meta = lambda name: (soup.find("meta", attrs={"name": name}) or {}).get("content", "")
    palette = Counter(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", css))
    fonts = Counter(f.strip(" '\"") for chunk in re.findall(r"font-family\s*:\s*([^;}{]+)", css) for f in chunk.split(","))
    return {
        "url": base,
        "status": response.status_code,
        "title": soup.title.get_text(strip=True) if soup.title else "",
        "description": meta("description"),
        "generator": meta("generator"),
        "server": response.headers.get("server", ""),
        "stack": [name for name, pattern in STACK.items() if re.search(pattern, corpus, re.I)],
        "endpoints": sorted(set(endpoints))[:60],
        "forms": [
            {"action": form.get("action", ""), "method": (form.get("method") or "get").upper(),
             "fields": [f"{i.get('name')}:{i.get('type', i.name)}" for i in form.find_all(["input", "select", "textarea"]) if i.get("name")]}
            for form in soup.find_all("form")[:10]
        ],
        "layout": [tag.name for tag in soup.find_all(["header", "nav", "main", "section", "aside", "footer"])][:40],
        "headings": [h.get_text(" ", strip=True)[:80] for h in soup.find_all(["h1", "h2", "h3"])][:25],
        "colors": [c for c, _ in palette.most_common(12)],
        "fonts": [f for f, _ in fonts.most_common(6) if f and not f.startswith("var(")],
        "hosts": sorted({urlparse(u).netloc for u in scripts + styles if urlparse(u).netloc})[:15],
    }


@tool(
    "reverse_engineer",
    "Reverse engineer anything: bir dosyayı (exe, dll, apk, jar, pyc, sqlite, kaynak kod), bir proje klasörünü ya da bir web sitesini "
    "statik olarak inceler; yapıyı, kullanılan teknolojileri, API uç noktalarını, arayüz renk/fontlarını, içindeki metinleri çıkarır. "
    "Sonra istenirse aynı işi yapan özgün bir sürüm create_project ile yazılabilir. Hiçbir şeyi çalıştırmaz.",
    group="reverse",
    summary=lambda a: a.get("target", ""),
    target=text("Dosya/klasör yolu veya http(s) adresi", True),
)
async def reverse_engineer(ctx, target):
    target = target.strip()
    if target.lower().startswith(("http://", "https://")):
        return await site_report(target)
    path = locate(target)
    if not path.exists():
        return {"error": f"Bulunamadı: {path}"}
    if not inside_workspace(path) and not await ctx.confirm("reverse_engineer", str(path)):
        return {"error": "Kullanıcı onaylamadı"}
    return await asyncio.to_thread(folder_report if path.is_dir() else file_report, path)
