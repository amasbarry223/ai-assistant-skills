# Implémentation (après validation de la spécification)

1. Choisir `assets/adapters/typescript` ou `python`. Pour une autre stack, porter la même logique.
2. Copier les fichiers selon les conventions du projet, sans écraser l'existant.
3. Configurer côté serveur : LLM_BASE_URL, LLM_MODEL, LLM_API_KEY. Ajouter les noms (sans valeurs) à `.env.example`. En TypeScript, les passer dans `config`.
4. Brancher l'authentification réelle. Pour un site public sans compte, identifier par session ou IP et plafonner la dépense globale.
5. Montrer le diff, puis tester : succès, 401, 429, entrée invalide, fournisseur en panne.

| Fournisseur | LLM_BASE_URL |
|---|---|
| OpenAI | https://api.openai.com/v1 |
| Gemini | https://generativelanguage.googleapis.com/v1beta/openai/ |
| DeepSeek | https://api.deepseek.com |
| Ollama (local) | http://localhost:11434/v1 |

Vérifier ces adresses et le nom du modèle dans la documentation du fournisseur. Anthropic : utiliser son SDK officiel, avec la même interface.

Mobile : l'application appelle le backend, jamais le fournisseur. Vérifier que la bibliothèque HTTP gère le streaming (React Native : souvent un module dédié). Un modèle embarqué sur le téléphone n'est pas couvert par ces adaptateurs.

## RAG (seulement si la spécification le prévoit)
Indexer avec `chunk` puis `embed`, en notant pour chaque morceau sa source et son propriétaire. Brancher `search` et `augment` dans le crochet `augment` de la route. Les droits viennent de l'authentification, jamais de la requête. Embeddings : variables séparées (EMBED_BASE_URL, EMBED_MODEL, EMBED_API_KEY), car le fournisseur de chat n'en propose pas forcément. Réindexer et supprimer quand les documents changent. Régler min_score sur des questions réelles.

## Outils
`tools.py` / `tools.ts` : boucle sans streaming, à exposer sur une route distincte avec la même authentification, les mêmes limites et le même contrôle des entrées que la route de chat. Déclarer `writes: False` seulement pour une lecture. L'interface affiche l'outil et ses arguments, puis appelle `confirm` au clic.

## Évaluations
Écrire au moins 10 cas tirés de la spécification (voir `assets/eval-cases.example.jsonl`), dont un accès aux données d'un autre utilisateur, puis lancer `scripts/run_evals.py` contre un environnement de test avant et après chaque changement de prompt ou de modèle.

Non couverts : historique persistant, IA embarquée sur mobile.
