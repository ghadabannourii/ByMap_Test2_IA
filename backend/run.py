"""
Point d'entrée Uvicorn pour Windows.

Sur Windows, Python 3.8+ utilise ProactorEventLoop par défaut.
psycopg v3 async requiert SelectorEventLoop.

Ce fichier force WindowsSelectorEventLoopPolicy AVANT qu'Uvicorn
crée sa boucle d'événements, ce qui n'est pas possible via --loop asyncio
quand le problème survient au niveau du policy global.

Usage :
    python run.py                     (développement)
    python run.py --port 8001         (port personnalisé)

En production Linux/Mac, ce fichier n'est pas nécessaire —
utiliser uvicorn directement.
"""

import sys

# Forcer SelectorEventLoop sur Windows avant tout import asyncio
if sys.platform == "win32":
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        loop="asyncio",
    )
