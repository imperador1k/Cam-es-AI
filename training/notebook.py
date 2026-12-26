"""Empacota código e dados locais num notebook autónomo, sem pesos."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
cells = []


def add(kind, source):
    cell = {
        "cell_type": kind,
        "metadata": {},
        "source": source.splitlines(keepends=True),
    }
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    cells.append(cell)


add(
    "markdown",
    """# CAMÕES AI · Laboratório 0.8 Alpha 3
### Português europeu • 36 etiquetas • CPU ou uma T4

Executar **Run All** no Kaggle com Internet ativa. A experiência compara TF-IDF e MiniLM quantizado com o mesmo classificador linear. Os dados sintéticos e o código seguem no notebook. Não são precisas chaves. O ajuste dos últimos blocos usa uma GPU se disponível. Reservar cerca de 600 MiB para os pesos e o tokenizador, além das dependências. O PyTorch vem instalado no Kaggle.
""",
)
add(
    "code",
    '''%pip install -q "scikit-learn>=1.4,<1.9" "onnxruntime>=1.20,<2" "tokenizers==0.21.4" "transformers==4.53.3" "safetensors>=0.5"''',
)
add(
    "markdown",
    "## 1 · Preparar a experiência\nO conteúdo desta célula é gerado a partir dos módulos de treino e dos três CSV.",
)
files = {
    f: f"{(ROOT / f).read_text(encoding='utf8')}"
    for f in [
        "training/train.py",
        "training/selective.py",
        "training/finetune.py",
        "datasets/contrast.csv",
        "training/predict.py",
        "training/encoder.py",
        "training/verify.py",
        "datasets/commands.csv",
        "datasets/probes.csv",
    ]
}
add(
    "code",
    """from pathlib import Path
import os, subprocess, sys
root = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else Path.cwd()
lab = root / "camoes08"
out = lab / "artifacts"
files = """
    + repr(files)
    + """
for name, data in files.items():
    path = lab / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf8")
""",
)
add(
    "markdown",
    "## 2 · Treinar e comparar as referências\nO encoder fica congelado. As métricas de regressão referem-se a exemplos já estudados.",
)
add(
    "code",
    """env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
subprocess.run([sys.executable, "training/train.py", "--encoder", "artifacts/cache"], cwd=lab, env=env, check=True)
print((out / "metrics.json").read_text())""",
)
add(
    "markdown",
    "## 3 · Afinar o detetor de pedidos\nQuatro épocas com dois blocos ajustáveis por defeito. Para uma experiência maior numa T4, definir DEPTH = 4 antes de executar esta célula. O limiar é escolhido apenas na calibração.",
)
add(
    "code",
    """DEPTH = 2
subprocess.run([sys.executable, "training/finetune.py","--depth",str(DEPTH)], cwd=lab, env=env, check=True)
print((out / "detector.json").read_text())""",
)
add(
    "markdown",
    "## 4 · Verificar e exportar\nGuardar o ZIP de resultados. Os pesos externos do encoder ficam fora deste arquivo.",
)
add(
    "code",
    """import shutil
subprocess.run([sys.executable, "training/verify.py", str(out)], cwd=lab, check=True)
print(shutil.copyfile(out / "results.zip", root / "CAMOES_08a3_resultados.zip"))""",
)
notebook = {
    "nbformat": 4,
    "nbformat_minor": 4,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        }
    },
    "cells": cells,
}
(ROOT / "notebooks/CAMOES_KAGGLE.ipynb").write_text(
    json.dumps(notebook, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
)
