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

<details>
<summary>Where to find what in the code</summary>

| Folder | Content |
|---|---|
| `wardrobe/api/` | the web server: startup, JSON API, shared dependencies, protection against other websites |
| `wardrobe/web/` | HTML pages (one file per area in `pages/`), templates, CSS and JavaScript |
| `wardrobe/services/` | the rules: garments, outfits, try-on jobs |
| `wardrobe/jobs/` | the worker that runs the models one after the other |
| `wardrobe/models/` | everything around the models: cut out, recognise, embed |
| `wardrobe/storage/` | database and image files |
| `wardrobe/twin/` | body measurements and body shape for "Mein Twin" |
| `wardrobe/evaluation/`, `training/`, `compression/` | dataset, metrics, fine-tuning, ONNX export |
| `scripts/` | command line programs by topic: `dataset`, `recognition`, `app`, `body3d` |
| `extension/` | the Chrome extension for Vinted |

A guided tour through the code is in [docs/so-funktioniert-der-code.md](docs/so-funktioniert-der-code.md) (German).

</details>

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

Then open <http://127.0.0.1:8001>, or `http://<IP of your computer>:8001` on a phone in the same Wi-Fi. There is no login, so keep it inside your home network. The app only answers to IP addresses and home network names such as `my-pc.local`. If you use another name, for example with Tailscale, start it with `CLOSETLENS_HOSTS=that.name`.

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

## My twin

The page "Mein Twin" shows a 3D body with your measurements. Height and weight are enough to start: the measurements are estimated from 2,018 people who were scanned in 3D, and each one comes with an honest range. On 487 other people the average error was about 3 cm for chest and waist and 2 cm for hips. If you own a tape measure, one real value also improves the others. Everything is calculated in the browser.

On the same page you can save a photo of yourself and try on a garment from the internet, alone or together with something from your wardrobe. This needs [FASHN VTON 1.5](https://github.com/fashn-AI/fashn-vton-1.5) and a graphics card on the server.

<details>
<summary>Setting up the try-on on Windows with an NVIDIA GPU</summary>

FASHN gets its own environment inside the ignored `data/` folder (several GB). Run this in the project folder:

```powershell
git clone https://github.com/fashn-AI/fashn-vton-1.5 data/m9/fashn
py -3.12 -m venv data/m9/venv
data/m9/venv/Scripts/python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
data/m9/venv/Scripts/python -m pip install ./data/m9/fashn "onnxruntime-gpu==1.26.*"
data/m9/venv/Scripts/python data/m9/fashn/scripts/download_weights.py --weights-dir data/m9/weights
```

Restart the app. The terminal then shows the time and the graphics memory of every try-on. On an RTX 2070 with 8 GB one garment takes about a minute.

</details>

The body needs a model file, which is built once from [BodyM](https://registry.opendata.aws/bodym/) (non-commercial use only, so it is not in the repo) and [Anny](https://github.com/naver/anny):

```bash
.venv/bin/python -m pip install anny==0.6.2
.venv/bin/python -m scripts.app.build_twin
```

## Browser extension for Vinted

[`extension/`](extension) is a small Chrome extension for second-hand shopping. It works without the ClosetLens server and keeps everything in the browser.

**Does it fit me?** Enter your usual sizes once. If you turn the hints on, Vinted's search results show which items are your size, and every item page gets a small box with the verdict and the reasons. Without them, a click on the icon does the same. For better answers, add clothes that fit you: flat measurements in the description count most, then your pieces from the same brand, then the size on the label.

Sizes that are written differently, such as "M", "FR 40", "UK 12" and "W29", are converted into the chest or waist they are made for. The tables average the size charts of 14 brands, 5 to 11 per table. Leaving one brand out and asking for its own sizes, the answer was "fits" for 88 % of men's letter sizes, 78 % of women's letter sizes and 53 % of women's number sizes. The rest was mostly one step off, because brands differ that much. Your own chest and waist help too: type them in or load the file from "Mein Twin".

**Find the best offer.** Give it a photo or a link. It recognises the garment with the same model as the app (int8, running in the browser), searches in up to three rounds and learns better search words from the most similar pictures. Then it ranks the results by match, condition, price and the estimated probability that the item is a fake, or simply by price.

Good to know:

- The fake probability is a hand-tuned Bayes estimate from price, wording, photos and seller reviews. It has not been checked against real fakes and proves nothing.
- Vinted's terms do not allow external software tools. One search opens up to eight pages one after the other in your own browser, but using it is your own risk. If Vinted asks whether you are human, the search stops and waits for you. The hints only read pages you open yourself.
- The search has only been tested against a mock of Vinted so far, and only vinted.de is supported.
- The size steps are rules of thumb too, and British and American shoe sizes are not converted.

To install it, run `npm install` in the `extension` folder (needs Node), open `chrome://extensions`, turn on developer mode, choose "Load unpacked" and pick the folder. The first photo search downloads the model once (95 MB). Tests run with `npm test`.

## What's next

I want to try clothes on my 3D body. So far I have simulated a T-shirt on two reference bodies, but not yet on my twin and not with my own clothes. Trying clothes on a photo is built into the app. With the demo photos it takes about a minute on my RTX 2070, a run with my own photo is still missing. What works and what doesn't is listed in [docs/meilenstein-reviews.md](docs/meilenstein-reviews.md) (German).

This is a learning project, and I build it together with Claude Code. My notes, including the wrong turns, are in [LERNPFAD.md](LERNPFAD.md) (German).

## License

[MIT](LICENSE). The models and the dataset have their own licenses.
