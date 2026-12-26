# ClosetLens

[![tests](https://github.com/braxmann/closetlens/actions/workflows/tests.yml/badge.svg)](https://github.com/braxmann/closetlens/actions/workflows/tests.yml)

Take a photo of a piece of clothing and ClosetLens cuts it out, works out what it is and puts it into your digital wardrobe. You can filter by type and colour, search for things like "red checked shirt" and find similar pieces. It also suggests outfits for the season and keeps track of what you actually wear. Everything runs locally on my own PC, and I use it from my phone.

![Gallery, outfit suggestions and detail view of the app](docs/screens.png)

<sub>The real app (the interface is in German), filled with drawn demo clothes instead of my own.</sub>

## How it works

```
phone / browser ──► FastAPI + htmx pages
                        │
                    services ──► SQLite + image files
                        │
                    GPU worker (one queue)
                        │
                    cut out ──► recognise attributes ──► embed for search
```

Every model sits behind a small Python interface (`typing.Protocol`), so I can swap one without touching the API or the database, and the tests run with fakes instead of a GPU.

## Which model recognises clothes best?

I started by asking a local vision language model and then wanted to know if I could beat it. All four approaches were measured on the same frozen test set of shop photos:

| | Category | Main colour | Time per image (RTX 2070) |
|---|---|---|---|
| Vision language model (qwen2.5vl:3b) | 86 % | 67 % | 1.9 s |
| Zero-shot with Marqo-FashionSigLIP | 93 % | 75 % | 0.01 s |
| Linear probe on its embeddings | **96 %** | 76 % | 0.02 s |
| Fine-tuning its last 2 blocks | **96 %** | **77 %** | 0.05 s |

The app uses the fine-tuned model, which took 8 minutes to train.

Things I did not expect:

- A plain linear probe gets the category right just as often as fine-tuning.
- PyTorch's built-in label smoothing broke my training as soon as I added class weights, so I wrote my own loss.
- Quantising MobileNet to int8 the easy way dropped category accuracy to 13 %. With the right calibration it stays at 93 %, at 4.7 MB and about 2 ms per image on a CPU.

**Good to know:** these are studio photos. I have not measured yet how well this holds up on phone photos. Marqo was also probably trained on parts of this dataset, so its numbers may be a bit optimistic.

Confidence intervals, method and all the details are in [docs/auswertung.md](docs/auswertung.md) (German).

## Run it

You need Python 3.12. The model weights are downloaded on the first start.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn wardrobe.api.main:app --host 0.0.0.0 --port 8001
```

On a Mac the models are off by default, so uploads just wait in the database. Put `CLOSETLENS_MODELS=1` in front of the last command to turn them on.

Then open <http://127.0.0.1:8001>, or `http://<IP of your computer>:8001` on a phone in the same Wi-Fi. There is no login, so keep it inside your home network.

My fine-tuned weights are not in the repo. Without them the app falls back to zero-shot recognition.

<details>
<summary>Windows with an NVIDIA GPU</summary>

Use `rembg[gpu]` instead of `rembg[cpu]` in `requirements.txt`, then:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install "onnxruntime-gpu==1.26.*"
```

The order matters. From 1.27 on, onnxruntime is built for CUDA 13 and silently falls back to the CPU.

</details>

Run the tests with `python -m pytest`. [Ollama](https://ollama.com) with `qwen2.5vl:3b` is only needed to repeat the vision language model comparison.

## Browser extension: does it fit me?

[`extension/`](extension) is a small Chrome extension for second-hand shopping on Vinted. Click it on an item page and it tells you whether the piece will probably fit, and why. It does not ask for body measurements. Instead you tell it about a few clothes that already fit you, and it compares, best source first:

1. flat measurements in cm, if the seller wrote them into the description and you measured a piece of your own
2. your pieces from the same brand
3. the size on the label, which is only a rough guide

It works without the ClosetLens server. It only reads the page you click it on, sends nothing anywhere and keeps your profile in the browser. The size steps are rules of thumb and I have not checked them against real purchases yet.

To install it, open `chrome://extensions`, turn on developer mode, choose "Load unpacked" and pick the `extension` folder. Run its tests with `npm test` in that folder (needs Node, no packages).

## What's next

I want to try clothes on a 3D avatar. So far I have simulated a T-shirt on two reference bodies, but my own body and my own clothes are still missing. Trying outfits on a photo is built into the app, but I have not completed a real run yet. What works and what doesn't is listed in [docs/meilenstein-reviews.md](docs/meilenstein-reviews.md) (German).

This is a learning project, and I build it together with Claude Code. My notes, including the wrong turns, are in [LERNPFAD.md](LERNPFAD.md) (German).

## License

[MIT](LICENSE). The models and the dataset have their own licenses.
