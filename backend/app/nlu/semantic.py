"""Understanding by meaning (third layer, after the AI model and the rules).

When the AI model is busy and the rules do not know the words, this compares the sentence with example sentences
by MEANING, in any of our languages, using multilingual-e5-small (Microsoft / intfloat, MIT licence; 8-bit ONNX
copy by Xenova, 118 MB). "mujhe Pune station ka rasta chahiye", "Pune station kaise jaun", "ಪುಣೆ ಸ್ಟೇಷನ್ ದಾರಿ" all
land next to the "directions" examples even though no rule lists those words.

Only the KIND of request comes from here (directions / call / ...); the place, the person and the message still
come from the rules' word handling (rules.extract_place / contact_and_message), so a place is never invented.
It answers only when the sentence is clearly closer to one kind than to every other; otherwise "unknown" as before.

Cost: ~170 MB of memory, ~10 ms a sentence. The example sentences are turned into vectors ONCE when the server image is built
(`python -m app.nlu.semantic build`), so the small free server only encodes the one sentence it was given.
No model files (local test runs, a failed download) = this layer is simply off.
"""
from __future__ import annotations

import hashlib
import json
import logging
import sys
import threading
from pathlib import Path

log = logging.getLogger("drivesafe.semantic")

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "e5-small"

# A few ways each request is said, in Hindi / Hinglish, Marathi, English and Kannada. Places in the examples do not
# matter (the meaning is what is compared); keep them varied so no place name decides the match.
EXAMPLES: dict[str, list[str]] = {
    "directions": [
        "mujhe station jana hai", "मुझे स्टेशन जाना है", "airport ka rasta batao", "एयरपोर्ट का रास्ता बताओ",
        "Hinjewadi kaise jaun", "हिंजवडी कैसे जाऊं", "mall tak le chalo", "मॉल तक ले चलो", "office pahunchna hai",
        "मला स्टेशनला जायचं आहे", "विमानतळाचा रस्ता दाखव", "स्वारगेटला कसं जायचं", "मला ऑफिसला सोड",
        "take me to the railway station", "I need to get to the airport", "how do I reach the bus stand",
        "show me the way to the mall", "drive me to my office", "navigate to the hospital",
        "ನನಗೆ ಸ್ಟೇಷನ್‌ಗೆ ಹೋಗಬೇಕು", "ಏರ್‌ಪೋರ್ಟ್‌ಗೆ ದಾರಿ ತೋರಿಸು", "ಮೆಜೆಸ್ಟಿಕ್‌ಗೆ ಹೇಗೆ ಹೋಗೋದು", "ಆಫೀಸ್‌ಗೆ ಕರ್ಕೊಂಡು ಹೋಗು",
        "station ka rasta chahiye", "airport chhod do", "mujhe mall pe utaar do", "hospital wale raste pe le lo",
        "बस स्टैंड पहुंचा दो", "ऑफिसला पोचव", "drop me at the bus stand", "I want directions to the airport",
        "ಬಸ್ ಸ್ಟ್ಯಾಂಡ್‌ಗೆ ಬಿಡು", "ಏರ್‌ಪೋರ್ಟ್ ದಾರಿ",
    ],
    "show_place": [
        "station kahan hai", "स्टेशन कहाँ है", "mall map pe dikhao", "स्टेशन कुठे आहे", "मॉल नकाशावर दाखव",
        "where is the railway station", "show me where the mall is", "ಸ್ಟೇಷನ್ ಎಲ್ಲಿದೆ", "ಮಾಲ್ ಎಲ್ಲಿ ಇದೆ ತೋರಿಸು",
        "mall kidhar hai", "station kidhar padta hai", "मॉल किधर पड़ता है", "हॉस्पिटल कुठे येतं",
    ],
    "search_nearby": [
        "paas mein petrol pump dikhao", "पास में पेट्रोल पंप", "nearest hospital kahan hai", "आसपास एटीएम ढूंढो",
        "जवळचा पेट्रोल पंप दाखव", "जवळ हॉस्पिटल शोध", "find a petrol pump near me", "any ATM nearby",
        "closest hospital please", "ಹತ್ತಿರ ಪೆಟ್ರೋಲ್ ಬಂಕ್ ಹುಡುಕು", "ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಎಲ್ಲಿದೆ",
        "koi ATM hai aas paas", "yahan paas koi dhaba hai", "आसपास कोई होटल है क्या", "इथे जवळ एटीएम आहे का",
        "is there a restaurant around here", "ಇಲ್ಲಿ ಹತ್ತಿರ ಹೋಟೆಲ್ ಇದೆಯಾ",
    ],
    "traffic": [
        "aage traffic kaisa hai", "आगे ट्रैफिक कैसा है", "road pe jam hai kya", "पुढे ट्रॅफिक आहे का",
        "how is the traffic ahead", "is there a jam on the road", "ಮುಂದೆ ಟ್ರಾಫಿಕ್ ಹೇಗಿದೆ",
    ],
    "route_info": [
        "kitna door hai", "कितनी देर लगेगी", "kitna time lagega pahunchne mein", "किती वेळ लागेल", "किती लांब आहे",
        "how far is it", "how long will it take", "ಎಷ್ಟು ದೂರ ಇದೆ", "ಎಷ್ಟು ಹೊತ್ತು ಆಗುತ್ತೆ",
    ],
    "call": [
        "mummy ko phone lagao", "माँ को फोन करो", "Rahul ko call karo", "भाई से बात कराओ", "आईला फोन लाव",
        "राहुलला कॉल कर", "call my brother", "phone Rahul", "ring my wife", "ಅಮ್ಮನಿಗೆ ಫೋನ್ ಮಾಡು", "ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡು",
    ],
    "message": [
        "customer ko bolo main aa raha hoon", "मम्मी को मैसेज करो खाना रखना", "बता दो पांच मिनट में पहुंचूंगा",
        "आईला सांग मी येतोय", "text my wife I am on the way", "tell the customer I will be late",
        "ಅಮ್ಮನಿಗೆ ಮೆಸೇಜ್ ಕಳಿಸು ಬರ್ತಿದ್ದೀನಿ", "bhai ko likh do main late hoon", "मैसेज भेज दो कि रास्ते में हूँ",
        "send a message saying I am stuck in traffic",
    ],
    "open_maps": [
        "maps kholo", "मैप खोलो", "नकाशा उघड", "open google maps", "start the map", "ಮ್ಯಾಪ್ ಓಪನ್ ಮಾಡು",
        "naksha kholo", "map chalu karo", "नक्शा दिखाओ",
    ],
    "greeting": [
        "namaste", "नमस्ते कैसे हो", "नमस्कार", "hello how are you", "good morning", "ನಮಸ್ಕಾರ",
    ],
    # sentences that are NOT a request: if one of these is closest, the answer stays "unknown"
    "none": [
        "aaj mausam accha hai", "आज बहुत गर्मी है", "khana kha liya kya", "आज खूप ऊन आहे", "मी जेवलो",
        "the weather is nice today", "I am feeling tired", "what is your name", "ಇವತ್ತು ತುಂಬಾ ಬಿಸಿಲು",
        "ha ha ha", "arre yaar kya hua", "bas aise hi", "ok ok", "hmm",
        "aaj office mein meeting thi", "kal match dekha kya", "mera phone garam ho raha hai", "चाय पीनी है",
        "कल छुट्टी है", "आज काम खूप होतं", "the movie was good", "my battery is low", "ಮನೆಗೆ ಬಂದ ಮೇಲೆ ಮಾತಾಡೋಣ",
        "gaana bajao", "bhai sun na", "kya bol raha hai tu", "abhi nahi baad mein", "थोड़ा रुको",
    ],
}

MIN_SCORE = 0.875  # mean cosine similarity of the 2 closest examples of a kind (unrelated sentences: ~0.80-0.87)
MIN_MARGIN = 0.012  # and this much closer to that kind than to any other kind
TOP_K = 2           # a kind is as close as the mean of its K closest examples (one odd example cannot decide)


def _examples_hash() -> str:
    return hashlib.sha256(json.dumps(EXAMPLES, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


class SemanticNlu:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.dir = model_dir
        self._ready: bool | None = None  # None = not loaded yet
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        model = (self.dir / "model.opt.onnx").exists() or (self.dir / "model.onnx").exists()
        return model and (self.dir / "sentencepiece.bpe.model").exists()

    def _load(self) -> bool:
        with self._lock:
            if self._ready is not None:
                return self._ready
            try:
                import numpy as np
                import onnxruntime as ort
                import sentencepiece as spm

                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 1
                opts.inter_op_num_threads = 1
                opts.enable_cpu_mem_arena = False  # small, steady memory on the 512 MB server
                # model.opt.onnx = already optimised when the image was built: loads fast on a slow CPU
                model = self.dir / "model.opt.onnx"
                if model.exists():
                    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
                else:
                    model = self.dir / "model.onnx"
                self.np = np
                self.session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
                # the model's own SentencePiece vocabulary (5 MB file, ~40 MB in memory; the 17 MB tokenizer.json
                # would take ~250 MB, too much for a 512 MB server). Same token ids: tested in test_meaning.py.
                self.sp = spm.SentencePieceProcessor(model_file=str(self.dir / "sentencepiece.bpe.model"))
                self.vecs, self.labels = self._example_vectors()
                self._ready = True
                log.info("meaning layer ready: %d examples", len(self.labels))
            except Exception as e:  # missing package / file, bad model: the layer is off, nothing else changes
                log.warning("meaning layer off: %s", e)
                self._ready = False
            return self._ready

    def warm_up(self) -> None:
        """Load now (in the background at server start), so no rider waits for it later."""
        if self.available:
            self._load()

    def _example_vectors(self):
        np = self.np
        cache = self.dir / "examples.npz"
        labels = [k for k, v in EXAMPLES.items() for _ in v]
        if cache.exists():
            data = np.load(cache)
            if str(data["hash"]) == _examples_hash():
                return data["vecs"], labels
        vecs = self.encode([s for v in EXAMPLES.values() for s in v])
        try:
            np.savez(cache, vecs=vecs, hash=np.array(_examples_hash()))
        except OSError:
            pass  # read-only disk: fine, they are in memory
        return vecs, labels

    def token_ids(self, text: str, limit: int = 64) -> list[int]:
        """XLM-R ids: <s>=0 ... </s>=2; SentencePiece pieces shift by 1 (fairseq), its unknown (0) becomes 3."""
        pieces = self.sp.encode(text)[: limit - 2]
        return [0, *[i + 1 if i else 3 for i in pieces], 2]

    def encode(self, texts: list[str]):
        np = self.np
        out = []
        for t in texts:  # one at a time: no padding, tiny memory
            ids = np.array([self.token_ids("query: " + t)], dtype=np.int64)
            mask = np.ones_like(ids)
            hidden = self.session.run(None, {"input_ids": ids, "attention_mask": mask,
                                             "token_type_ids": np.zeros_like(ids)})[0]
            v = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)  # mean of the words
            out.append(v[0] / np.linalg.norm(v[0]))
        return np.stack(out)

    def scores(self, text: str) -> list[tuple[str, float]]:
        """Every kind with its closeness to the sentence, closest first."""
        sims = self.vecs @ self.encode([text])[0]
        per: dict[str, list[float]] = {}
        for label, s in zip(self.labels, sims):
            per.setdefault(label, []).append(float(s))
        best = {k: sum(sorted(v, reverse=True)[:TOP_K]) / min(TOP_K, len(v)) for k, v in per.items()}
        return sorted(best.items(), key=lambda kv: kv[1], reverse=True)

    def classify(self, text: str) -> tuple[str, float] | None:
        """(intent, score) when the sentence clearly means one request; None when unsure or the layer is off."""
        if not text.strip() or not self.available or not self._load():
            return None
        ranked = self.scores(text)
        (top, score), runner = ranked[0], ranked[1][1]
        if top == "none" or score < MIN_SCORE or score - runner < MIN_MARGIN:
            return None
        return top, round(score, 3)


def build(model_dir: Path = MODEL_DIR) -> None:
    """Run when the server image is built: optimise the model once (model.opt.onnx) and turn the example sentences
    into vectors once (examples.npz), so the small server only loads them."""
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED
    opts.optimized_model_filepath = str(model_dir / "model.opt.onnx")
    ort.InferenceSession(str(model_dir / "model.onnx"), opts, providers=["CPUExecutionProvider"])
    nlu = SemanticNlu(model_dir)
    assert nlu._load(), "model failed to load"
    print("optimised model + examples encoded:", len(nlu.labels))


if __name__ == "__main__" and sys.argv[1:] == ["build"]:
    logging.basicConfig(level=logging.INFO)
    build()
