"""MiniLM multilingue congelado com pooling médio e normalização L2."""

import hashlib
import urllib.request
from pathlib import Path

import numpy as np

ROOT = "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/"
FILES = {
    "config.json": "6300193cb75e01cf80c96decef7187dfb33094d97cc1490b7ead6ff134476e4e",
    "model.safetensors": "eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
    "onnx/model_quint8_avx2.onnx": "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
}


def fetch(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / Path(name).name
    if not file.exists():
        urllib.request.urlretrieve(ROOT + name, file)
    if hashlib.sha256(file.read_bytes()).hexdigest() != FILES[name]:
        raise ValueError(
            f"Ficheiro inválido. Remover e repetir a transferência de {file}"
        )
    return file


def embed(texts, folder):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(fetch(folder, "tokenizer.json")))
    tok.enable_truncation(max_length=128)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(
        str(fetch(folder, "onnx/model_quint8_avx2.onnx")),
        options,
        providers=["CPUExecutionProvider"],
    )
    batches = []
    for start in range(0, len(texts), 32):
        encoded = tok.encode_batch(texts[start : start + 32])
        ids = np.array([item.ids for item in encoded], dtype=np.int64)
        mask = np.array([item.attention_mask for item in encoded], dtype=np.int64)
        hidden = session.run(
            None,
            {
                "input_ids": ids,
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(ids),
            },
        )[0]
        pooled = (hidden * mask[:, :, None]).sum(1) / mask.sum(1, keepdims=True)
        batches.append(
            pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        )
    return np.vstack(batches)
