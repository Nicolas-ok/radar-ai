"""Standalone local embedding worker. Runs under the optional isolated Python."""

import hashlib
import json
import sys
from pathlib import Path

CATALOG = {
    "source": "identify which model generated a text",
    "speech": "speech recognition and transcription",
    "translation": "translate text between languages",
    "repair": "automatically repair software bugs",
    "retrieval": "retrieve relevant documents",
    "objects": "detect objects in images",
    "review": "peer review of scientific papers",
    "forecast": "forecast time series",
    "design": "generate images from text",
    "maintenance": "predict equipment failures",
    "navigation": "navigate websites to complete tasks",
    "compact": "compress neural network models",
    "edit": "edit existing source code",
    "training": "train models more efficiently",
    "long": "reason over long documents",
    "3d": "generate 3D objects",
    "video": "generate videos",
    "sound": "generate speech from text",
    "reason": "solve mathematical problems",
    "manipulate": "robotic manipulation of objects",
    "classification": "classify images",
}
HASHES = {
    "tok": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
}


def main():
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    root = Path(sys.prefix).parent
    files = {}
    for ext, digest in HASHES.items():
        data = (root / ("all-MiniLM-L6-v2." + ext)).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Archivo de MiniLM inválido")
        files[ext] = data
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 3
    session = ort.InferenceSession(
        files.pop("onnx"), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    tokenizer = Tokenizer.from_str(files["tok"].decode())
    tokenizer.enable_truncation(max_length=160)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("[PAD]"), pad_token="[PAD]")

    def embed(texts):
        vectors = []
        for i in range(0, len(texts), 4):
            rows = tokenizer.encode_batch(texts[i : i + 4])
            features = {
                name: np.asarray([getattr(row, attr) for row in rows], dtype=np.int64)
                for name, attr in (
                    ("input_ids", "ids"),
                    ("attention_mask", "attention_mask"),
                    ("token_type_ids", "type_ids"),
                )
            }
            out = session.run(None, {k.name: features[k.name] for k in session.get_inputs()})[0]
            mask = features["attention_mask"][:, :, None]
            v = (out * mask).sum(1) / mask.sum(1)
            vectors.append(v / np.linalg.norm(v, axis=1, keepdims=True))
        return np.vstack(vectors)

    queries = json.load(sys.stdin)
    catalog = embed(list(CATALOG.values()))
    scores = embed(queries) @ catalog.T
    answer = []
    for row in scores:
        a, b = np.argsort(-row)[:2]
        answer.append([list(CATALOG)[a], float(row[a]), float(row[b])])
    print(json.dumps(answer, allow_nan=False))


if __name__ == "__main__":
    main()
