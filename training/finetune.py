"""Ajusta os últimos blocos MiniLM para detetar pedidos, sem executar intenções."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from encoder import fetch
from safetensors.torch import load_file, save_file
from selective import evaluate
from tokenizers import Tokenizer
from torch import nn
from train import load, package
from transformers import BertModel


class Detector(nn.Module):
    def __init__(self, block, classes=2):
        super().__init__()
        self.blocks = block
        self.head = nn.Linear(384, classes)

    def forward(self, states, mask):
        attention = (1 - mask[:, None, None, :].float()) * -10000
        hidden = states
        for block in self.blocks:
            hidden = block(hidden, attention_mask=attention)[0]
        pooled = (hidden * mask[:, :, None]).sum(1) / mask.sum(1, keepdim=True)
        return self.head(pooled)


@torch.no_grad()
def encode(texts, folder, device, depth):
    for name in ("config.json", "model.safetensors", "tokenizer.json"):
        fetch(folder, name)
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tokenizer.enable_padding(length=32, pad_id=1, pad_token="<pad>")
    tokenizer.enable_truncation(max_length=32)
    backbone = BertModel.from_pretrained(
        folder, local_files_only=True, attn_implementation="eager"
    ).eval()
    block = backbone.encoder.layer[-depth:]
    backbone.encoder.layer = backbone.encoder.layer[:-depth]
    backbone.to(device)
    enc = tokenizer.encode_batch(texts)
    ids = torch.tensor([item.ids for item in enc], device=device)
    mask = torch.tensor([item.attention_mask for item in enc], device=device)
    states = torch.cat(
        [
            backbone(ids[i : i + 32], attention_mask=mask[i : i + 32]).last_hidden_state
            for i in range(0, len(ids), 32)
        ]
    )
    return block, states, mask


def fit(net, states, mask, y, epochs=4):
    n = len(y)
    device = states.device
    optimizer = torch.optim.AdamW(
        [
            {"params": net.blocks.parameters(), "lr": 5e-5},
            {"params": net.head.parameters(), "lr": 1e-3},
        ]
    )
    history = []
    net.train()
    for _ in range(epochs):
        total = 0
        for idx in torch.randperm(n, device=device).split(32):
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(net(states[idx], mask[idx]), y[idx])
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            optimizer.step()
            total += loss.item() * len(idx)
        history.append(total / n)
    net.eval()
    return history


def run(folder, out, depth):
    from predict import Classifier

    start = time.perf_counter()
    torch.set_num_threads(2)
    torch.manual_seed(77)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    groups = load()
    texts, labels = zip(*(row for group in groups.values() for row in group))
    raw = Classifier(out).predict(texts)
    n = len(groups["train"])
    block, states, mask = encode(texts, folder, device, depth)
    net = Detector(block).to(device)
    y = torch.tensor([int(k != "ignorar") for k in labels[:n]], device=device)
    history = fit(net, states, mask, y)
    weights = out / "detector.safetensors"
    save_file(net.state_dict(), weights)
    with torch.no_grad():
        reference = net(states[:32], mask[:32])
        net.load_state_dict(load_file(weights))
        torch.testing.assert_close(reference, net(states[:32], mask[:32]))
        scores = (
            torch.cat(
                [
                    net(states[i : i + 32], mask[i : i + 32]).softmax(1)[:, 1]
                    for i in range(0, len(texts), 32)
                ]
            )
            .cpu()
            .numpy()
        )
    if not np.all(np.isfinite(scores)):
        raise ValueError("Pontuação inválida")
    report = evaluate(groups, raw, scores, out / "detector.csv")
    report.update(
        device=str(device),
        depth=depth,
        peak_cuda_bytes=torch.cuda.max_memory_allocated()
        if device.type == "cuda"
        else None,
        torch=str(torch.__version__),
        seed=77,
        epochs=len(history),
        training_loss=history,
        parameters=sum(p.numel() for p in net.parameters()),
        seconds=round(time.perf_counter() - start, 2),
    )
    (out / "detector.json").write_text(json.dumps(report, indent=2) + "\n")
    previous = json.loads((out / "manifest.json").read_text())
    names = set(previous) | {"detector.csv", "detector.json", "detector.safetensors"}
    package(out, [out / name for name in sorted(names)])
    print(report)


def inspect(text, folder, out):
    from predict import Classifier

    torch.set_num_threads(2)
    raw = Classifier(out).predict([text])[0]
    metadata = json.loads((out / "detector.json").read_text())
    threshold = metadata["threshold"]
    block, states, mask = encode(
        [text], folder, torch.device("cpu"), metadata.get("depth", 1)
    )
    net = Detector(block).eval()
    weights = load_file(out / "detector.safetensors")
    net.load_state_dict(
        {k.replace("block.", "blocks.0."): v for k, v in weights.items()}
    )
    with torch.no_grad():
        score = net(states, mask).softmax(1)[0, 1].item()
    print(
        json.dumps(
            {
                "raw": raw,
                "score": score,
                "threshold": threshold,
                "prediction": raw if score >= threshold else "ignorar",
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("artifacts/cache"))
    parser.add_argument("--out", type=Path, default=Path("artifacts"))
    parser.add_argument("--text")
    parser.add_argument("--depth", type=int, choices=[1, 2, 4], default=2)
    args = parser.parse_args()
    if args.text:
        inspect(args.text, args.cache, args.out)
    else:
        run(args.cache, args.out, args.depth)
