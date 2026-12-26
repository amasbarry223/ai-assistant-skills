#!/usr/bin/env python3
"""Relevé en lecture seule d'un projet. N'ouvre aucun fichier .env réel."""
import json, os, re, sys
from pathlib import Path

SKIP = {".git", "node_modules", "vendor", "dist", "build", ".next", ".nuxt", "venv", ".venv",
        "__pycache__", "target", "Pods", ".dart_tool", ".gradle", "coverage", ".agents", ".claude"}
CODE = {".js", ".jsx", ".ts", ".tsx", ".py", ".php", ".java", ".kt", ".swift", ".dart",
        ".rb", ".go", ".cs", ".vue", ".svelte", ".prisma", ".sql"}
MANIFESTS = {"package.json", "requirements.txt", "pyproject.toml", "composer.json", "pubspec.yaml",
             "pom.xml", "build.gradle", "build.gradle.kts", "go.mod", "Gemfile", "Podfile"}
STACK = ["react-native", "expo", "next", "react", "vue", "nuxt", "angular", "svelte", "express",
         "nestjs", "fastapi", "django", "flask", "laravel", "spring-boot", "flutter", "rails",
         "prisma", "mongoose", "sequelize", "typeorm", "supabase", "firebase"]
AI = ["openai", "anthropic", "generative-ai", "google-genai", "deepseek", "ollama", "langchain",
      "llamaindex", "llama-index", "transformers", "pgvector", "chromadb", "pinecone", "qdrant"]
PATTERNS = {
    "modeles_de_donnees": r"(^\s*model\s+\w+\s*\{|CREATE TABLE|mongoose\.Schema|new Schema\(|models\.Model\b|@Entity\b|extends Model\b|sequelize\.define)",
    "routes_api": r"(\b(app|router)\.(get|post|put|patch|delete)\(|@(app|router)\.(get|post|put|patch|delete)\(|@(Get|Post|Put|Delete|RequestMapping|GetMapping|PostMapping)\b|Route::(get|post|put|delete)|export\s+(async\s+)?function\s+(GET|POST|PUT|DELETE)\b|\bpath\(['\"])",
    "authentification": r"(?i)(passport|next-?auth|jsonwebtoken|\bjwt\b|sanctum|firebase/auth|supabase\.auth|login_required|OAuth)",
}
SECRET = re.compile(r"(sk-[A-Za-z0-9_\-]{20,}|AIza[A-Za-z0-9_\-]{30,})")


def walk(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            yield Path(folder) / name


def has(word, text):
    return re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", text) is not None


def scan(root):
    out = {"manifestes": [], "stack": set(), "ia_existante": set(), "fichiers_env": [],
           "secrets_suspects": [], **{k: [] for k in PATTERNS}}
    for path in walk(root):
        rel = path.relative_to(root).as_posix()
        if path.name.startswith(".env"):
            out["fichiers_env"].append(rel)
            continue
        if path.name not in MANIFESTS and path.suffix not in CODE:
            continue
        try:
            if path.is_symlink() or path.stat().st_size > 500_000:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if path.name in MANIFESTS:
            low = text.lower()
            out["manifestes"].append(rel)
            out["stack"].update(w for w in STACK if has(w, low))
            out["ia_existante"].update(w for w in AI if has(w, low))
            continue
        if SECRET.search(text):
            out["secrets_suspects"].append(rel)  # le chemin seulement, jamais la valeur
        for key, pattern in PATTERNS.items():
            if re.search(pattern, text, re.MULTILINE):
                out[key].append(rel)
    return {k: sorted(v)[:40] for k, v in out.items()}


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        sys.exit(f"Dossier introuvable : {root}")
    print(json.dumps(scan(root), indent=2, ensure_ascii=False))
