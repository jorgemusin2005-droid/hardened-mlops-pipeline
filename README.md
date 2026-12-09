# hardened-mlops-pipeline

[![DevSecOps](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/actions/workflows/devsecops.yml/badge.svg)](https://github.com/jorgemusin2005-droid/hardened-mlops-pipeline/actions/workflows/devsecops.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

El pipeline verifica un artefacto lineal en JSON antes de cargarlo y filtra entradas con señales de manipulación. La inferencia se ejecuta offline en una imagen distroless sin usuario root.

```mermaid
flowchart LR
    A["Modelo JSON + huella aprobada"] --> B["SHA-256 y esquema"]
    C["Lote JSONL"] --> D["Validación y detección de señales"]
    B --> E["Inferencia"]
    D --> E
    D --> F["Rechazo registrado"]
    E --> G["Resultado auditable"]
```

## Arranque rápido

```bash
docker compose up --build --abort-on-container-exit --exit-code-from app
python main.py
python -m unittest discover -s tests -v
```

Compose procesa un lote limpio. El comando local procesa tres casos sintéticos: admite una entrada, rechaza un intento explícito de sobrescribir instrucciones y rechaza una característica fuera del rango. Código 0 para un lote aceptado, 1 para rechazos y 2 para artefacto o lote ilegible.

## Security Considerations

El SHA-256 esperado debe mantenerse fuera del control de quien suministra el modelo. El ejemplo versiona ambos para facilitar la reproducción. Se valida el esquema de modelos JSON sin deserialización ejecutable. El filtro textual y los rangos detectan señales concretas, con cobertura limitada frente a evasión y envenenamiento dentro de la distribución. El flujo de ejemplo usa inferencia lineal. La imagen se analiza para dependencias, paquetes y secretos.

## CI y entrega

GitHub Actions ejecuta Ruff, mypy en modo estricto, pruebas unitarias, Bandit y escaneos de repositorio e imagen con Trivy. Los tags `vX.Y.Z` publican en GHCR la imagen que superó el escaneo.
