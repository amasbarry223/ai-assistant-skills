# Choisir l'architecture

| Situation | Orientation |
|---|---|
| Recherche simple, FAQ fixe | Recherche classique, sans LLM |
| Prototype, peu de volume, pas de matériel | API externe |
| Données qui ne doivent pas sortir | Modèle local (serveur propre) |
| Hors ligne sur mobile | Petit modèle sur l'appareil |
| Mélange de données sensibles et de questions générales | Hybride avec règle de routage explicite |
| Réponses tirées de documents changeants | RAG |
| Données structurées en base | Appel d'outils vers des fonctions du backend, pas de SQL libre |

Fournisseurs à considérer : OpenAI, Anthropic, Google Gemini, DeepSeek ; en local : Ollama, llama.cpp, vLLM.

Comparer : qualité sur les langues visées, coût mensuel estimé (conversations x tokens x tarif vérifié, hypothèses écrites), latence, confidentialité et région d'hébergement, effort de maintenance.

Toujours prévoir une interface unique `LLMProvider` (chat, streaming, outils) et le nom du modèle en configuration.
