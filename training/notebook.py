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
    """# CAMÕES AI · Laboratório 0.8 Alpha 9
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
    "## 1 · Preparar a experiência\nO conteúdo desta célula é gerado a partir dos módulos de treino e dos cinco CSV.",
)
files = {
    f: f"{(ROOT / f).read_text(encoding='utf8')}"
    for f in [
        "training/train.py",
        "training/speech.py",
        "training/neural.py",
        "training/pilot.py",
        "datasets/pilot.csv",
        "datasets/speech.csv",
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
print((out / "metrics.json").read_text())
print((out / "speech.json").read_text())""",
)
add(
    "markdown",
    "## 3 · Afinar o detetor de pedidos\nQuatro épocas por experiência. Em CUDA, comparar um, dois e quatro blocos na mesma GPU. Em CPU, executar apenas dois. Cada pasta conserva o seu próprio ZIP.",
)
add(
    "code",
    """import torch, shutil
depths = [1, 2, 4] if torch.cuda.is_available() else [2]
for depth in depths:
    trial = lab / f"depth_{depth}"
    trial.mkdir(exist_ok=True)
    import json
    manifest = json.loads((out / "manifest.json").read_text())
    for name in [*manifest, "manifest.json"]:
        shutil.copyfile(out / name, trial / name)
    subprocess.run([sys.executable, "training/finetune.py", "--out", str(trial), "--depth", str(depth)], cwd=lab, env=env, check=True)
    subprocess.run([sys.executable, "training/verify.py", str(trial)], cwd=lab, check=True)
    report = json.loads((trial / "detector.json").read_text())
    print(depth, report["seconds"], report["peak_cuda_bytes"], report["calibration"]["selected"])
    shutil.copyfile(trial / "results.zip", root / f"CAMOES_08a9_depth_{depth}.zip")""",
)
add(
    "markdown",
    "## 4 · Distinguir ordens, perguntas, comentários e negações\nOito épocas nos dois últimos blocos. O ensaio compara os resultados antes e depois de recarregar os pesos. As frases pertencem ao conjunto sintético.",
)
add(
    "code",
    """subprocess.run([sys.executable, "training/neural.py"], cwd=lab, env=env, check=True)
subprocess.run([sys.executable, "training/pilot.py"], cwd=lab, env=env, check=True)
neural = out / "neural"
print((neural / "neural.json").read_text())
print((neural / "pilot.json").read_text())
print(shutil.copyfile(neural / "results.zip", root / "CAMOES_08a9_enunciados.zip"))""",
)
add(
    "markdown",
    "## 5 · Verificar e exportar\nGuardar o ZIP de resultados. Os pesos externos do encoder ficam fora deste arquivo.",
)
add(
    "code",
    """import shutil
subprocess.run([sys.executable, "training/verify.py", str(out)], cwd=lab, check=True)
print(shutil.copyfile(lab / "depth_2/results.zip", root / "CAMOES_08a9_resultados.zip"))""",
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
