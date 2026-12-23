"""Beastonish: metni seslendirir, gercek hayvan goruntuleriyle dikey video yapar. Yukleme YAPMAZ."""
import os, sys, json, re, io, base64, time, wave, math, difflib, subprocess, requests
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
KOK = os.path.dirname(os.path.abspath(__file__)); CIK = os.path.join(KOK, "out"); os.makedirs(CIK, exist_ok=True)
KEY = os.environ.get("BEAST_GEMINI_API_KEY", "").strip(); PX = os.environ.get("PEXELS_API_KEY", "").strip()
API = "https://generativelanguage.googleapis.com/v1beta"; W, H, FPS = 1080, 1920, 30
SES = os.environ.get("BEAST_VOICE") or "Achird"
TARZ = "warm, curious and playful storyteller talking to a friend, lively natural pace, amused at the punchlines, never like an announcer"
YEL, PUR, CRE, ORA = "#FFC21A", "#3A1B45", "#FFF3DA", "#FF5A2A"
fnt = lambda s: ImageFont.truetype(os.path.join(KOK, "ArchivoBlack-Regular.ttf"), s)
sade = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("’", "'"))

# ---------- Gemini ----------
def modeller():
    r = requests.get(f"{API}/models", params={"pageSize": 1000}, headers={"x-goog-api-key": KEY}, timeout=60); r.raise_for_status()
    return [m["name"].split("/")[-1] for m in r.json()["models"] if "generateContent" in m.get("supportedGenerationMethods", [])]
surum = lambda m: float((re.findall(r"gemini-(\d+(?:\.\d+)?)", m) or [0])[0])
def istek(ms, govde):
    son = ""
    for m in ms:
        for d in range(3):
            try: r = requests.post(f"{API}/models/{m}:generateContent", json=govde(m), headers={"x-goog-api-key": KEY}, timeout=180)
            except requests.RequestException as e: son = f"{m} {type(e).__name__}"; print(son); break
            if r.status_code == 200:
                j = r.json()
                try: j["candidates"][0]["content"]["parts"][0]; print("model", m); return j
                except (KeyError, IndexError): son = f"{m} bos cevap"; print(son); continue
            son = f"{m} {r.status_code} {r.text[:200]}"; print(son)
            if r.status_code in (500, 503): time.sleep(12 * (d + 1)); continue
            break
    raise RuntimeError("Gemini olmadi: " + son)
def seslendir(metin, yol):
    ms = sorted([m for m in modeller() if "tts" in m], key=lambda m: ("flash" in m and "lite" not in m, surum(m)), reverse=True)[:5]; print("ses motorlari", ms)
    def g(m):
        p = {"text": metin, "speech_metadata": {"style": TARZ}} if surum(m) >= 3.5 else {"text": f"Say in a {TARZ} way: {metin}"}
        return {"contents": [{"role": "user", "parts": [p]}], "generationConfig": {"responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": SES}}}}}
    d = istek(ms, g)["candidates"][0]["content"]["parts"][0]["inlineData"]; b = base64.b64decode(d["data"])
    if b[:4] == b"RIFF": open(yol, "wb").write(b)
    else:
        with wave.open(yol, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(int((re.findall(r"rate=(\d+)", d.get("mimeType", "")) or [24000])[0])); w.writeframes(b)

# ---------- zamanlama ----------
def hizala(metin, yol):
    from faster_whisper import WhisperModel
    ss, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", yol, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout, "f4").copy(), word_timestamps=True, beam_size=5)
    D = [(sade(w.word), w.start, w.end) for s in ss for w in (s.words or []) if sade(w.word)]
    K = metin.split(); S = [sade(k) for k in K]; T = [None] * len(K); m = difflib.SequenceMatcher(None, S, [d[0] for d in D], autojunk=False)
    for a, b, n in m.get_matching_blocks():
        for i in range(n): T[a + i] = [D[b + i][1], D[b + i][2]]
    print("ses-metin uyumu", round(m.ratio(), 3), "| duyulan:", " ".join(d[0] for d in D))
    son = D[-1][2]
    for i in range(len(T)):
        if T[i] is None:
            j = next((q for q in range(i, len(T)) if T[q]), None); a = T[i - 1][1] if i else 0.; b = T[j][0] if j is not None else son; n = (j or len(T)) - i
            T[i] = [a, a + max(.05, (b - a) / n)]
    return K, T, m.ratio()
def yer(metin, K, parca, bas=0):
    c = metin.index(parca, bas); return len(metin[:c].split())

# ---------- goruntu ----------
def adaylar(q, kul):
    L = []
    for y in ("portrait", "landscape"):
        r = requests.get("https://api.pexels.com/v1/videos/search", params={"query": q, "orientation": y, "per_page": 15}, headers={"Authorization": PX}, timeout=30)
        L += [v for v in r.json().get("videos", []) if v["id"] not in kul and v["duration"] >= 4]
    return L
def sec(v):
    """her cekim icin adaylari topla, tek istekte gozle sectir"""
    P = []; A = []
    for i, s in enumerate(v["shots"]):
        L = {}
        for q in s["q"]:
            for x in adaylar(q, L)[:9]: L[x["id"]] = x
        A.append(list(L.values())[:12]); P.append({"text": f"SHOT {i}: need {s['need']}. Options:"}); g = Image.new("RGB", (4 * 240, 3 * 240)); d = ImageDraw.Draw(g)
        for k, x in enumerate(A[-1]):
            im = Image.open(io.BytesIO(requests.get(x["image"].split("?")[0] + "?auto=compress&w=360", timeout=30).content)).convert("RGB"); im.thumbnail((240, 240)); X, Y = k % 4 * 240, k // 4 * 240
            g.paste(im, (X, Y)); d.rectangle([X, Y, X + 62, Y + 44], fill="black"); d.text((X + 6, Y + 2), str(k), font=fnt(32), fill="yellow")
        b = io.BytesIO(); g.save(b, "JPEG", quality=80); P.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}}); g.save(f"{CIK}/aday{i}.jpg", quality=70)
    P.append({"text": "For each shot rank the 4 best options that REALLY show what is needed (correct animal, alive and natural, no people as the subject, no cooked food, no drawings, no text). Avoid ranking the same looking clip first in two shots. Return only JSON: {\"0\":[best,second,third,fourth],...}"})
    ms = sorted([m for m in modeller() if m.startswith("gemini-") and "flash" in m and not re.search("tts|image|live|audio|exp|computer|thinking", m)], key=lambda m: ("preview" not in m, surum(m), "lite" not in m), reverse=True)[:5]
    j = istek(ms, lambda m: {"contents": [{"role": "user", "parts": P}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
    R = json.loads("".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])); print("secim", R); kul = set(); O = []
    for i, L in enumerate(A):
        R_ = [L[k] for k in R.get(str(i), []) if isinstance(k, int) and k < len(L)]
        x = next((x for x in R_ if x["id"] not in kul), None) or (R_ or L)[0]; kul.add(x["id"]); O.append(x)
    return O
def indir(x, yol):
    f = sorted([f for f in x["video_files"] if f.get("file_type") == "video/mp4" and min(f.get("width") or 0, f.get("height") or 0) >= 1000] or x["video_files"], key=lambda f: (f.get("width") or 0) * (f.get("height") or 0))[0]
    with requests.get(f["link"], stream=True, timeout=120) as r, open(yol, "wb") as h:
        r.raise_for_status()
        for p in r.iter_content(1 << 20): h.write(p)

# ---------- muzik ----------
def efekt(sn, gecis, vurgu, yol):
    sr = 44100; o = np.zeros(int(sn * sr) + sr, "f4"); rng = np.random.default_rng(1)
    def ekle(w, t0): i = max(0, int(t0 * sr)); w = w[:len(o) - i]; o[i:i+len(w)] += w.astype("f4")
    for g in gecis:   # yumusak ruzgar
        n = int(.34 * sr); w = rng.standard_normal(n); F_ = np.fft.rfft(w); f = np.fft.rfftfreq(n, 1/sr); w = np.fft.irfft(F_ * np.exp(-((np.log(f + 1) - math.log(1500)) / .7) ** 2), n); w /= abs(w).max(); ekle(w * np.sin(np.linspace(0, math.pi, n)) ** 2 * .35, g - .17)
    for g in vurgu:   # tok vurus
        t = np.arange(int(.4 * sr)) / sr; ekle(np.sin(2*np.pi*(55*t + 7*(1 - np.exp(-t*30)))) * np.exp(-t*9) * .9, g)
    o = np.clip(o[:int(sn * sr)], -1, 1)
    with wave.open(yol, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((o * 26000).astype("<i2").tobytes())
def muzik(sn, yol):
    """kendi urettigimiz hafif, merakli bir alt melodi (telif yok)"""
    sr = 44100; n = int(sn * sr); o = np.zeros(n + sr * 3, "f4"); vur = 60 / 104 / 2
    A = [[57, 64, 69, 72], [53, 60, 65, 69], [48, 55, 60, 64], [55, 62, 67, 71]]; D = [0, 2, 1, 3, 2, 1, 3, 2]; rng = np.random.default_rng(3)
    def nota(p, u, a, t0, bas=False):
        t = np.arange(int(u * sr)) / sr; f = 440 * 2 ** ((p - 69) / 12)
        w = (np.sin(2*np.pi*f*t) * np.exp(-t*3) if bas else (np.sin(2*np.pi*f*t) + .35*np.sin(2*np.pi*4*f*t)*np.exp(-t*22)) * np.exp(-t*7)) * a * np.minimum(1, t/.004); i = int(t0*sr); w = w[:max(0, len(o)-i)]; o[i:i+len(w)] += w.astype("f4")
    k = 0
    while k * vur < sn:
        ak = A[(k // 8) % 4]
        if k % 8 in (0, 3, 6): nota(ak[0] - 12, .7, .5, k * vur, True)
        nota(ak[D[k % 8]] + 12, .6, .22 * (1 if k % 2 == 0 else .7), k * vur + rng.uniform(0, .006)); k += 1
    o = o[:n]; o[-sr:] *= np.linspace(1, 0, sr); o /= abs(o).max() + 1e-6
    with wave.open(yol, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((o * 26000).astype("<i2").tobytes())

# ---------- yazi ve cizim ----------
def yazi(S, boy, ara=16):
    """[(kelime, renk)] tek satir, kalin dis hatli RGBA"""
    f = fnt(boy); k = max(6, boy // 9); gs = [f.getlength(s) for s, _ in S]; bos = f.getlength(" ") * .85; w = int(sum(gs) + bos * (len(S) - 1)) + 2 * k + 8
    im = Image.new("RGBA", (w, int(boy * 1.35) + 2 * k)); d = ImageDraw.Draw(im); x = k + 4
    for (s, r), g in zip(S, gs): d.text((x, k), s, font=f, fill=r, stroke_width=k, stroke_fill="#170A1D"); x += g + bos
    if w > 960: im = im.resize((960, int(im.height * 960 / w)), Image.LANCZOS)
    return im
def etiket(s, renk):
    f = fnt(84); w = int(f.getlength(s)) + 90; im = Image.new("RGBA", (w, 150)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, 149], 40, fill=renk); d.text((w / 2, 74), s, font=f, fill="white", anchor="mm"); return im
def kalp(d, cx, cy, r, renk):
    P = []
    for i in range(80):
        t = i / 80 * 2 * math.pi; P.append((cx + r * 16 * math.sin(t) ** 3 / 16, cy - r * (13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)) / 16))
    d.polygon(P, fill=renk)
_KB = {}
def kalp_im(r, ust, alt_):
    """hacimli, parlak kalp"""
    if (r, ust) in _KB: return _KB[r, ust]
    from PIL import ImageFilter
    s = 3; n = int(r * 2.9) * s; m = Image.new("L", (n, n)); kalp(ImageDraw.Draw(m), n/2, n/2 - r*.1*s, r*s, 255); y, x = np.mgrid[0:n, 0:n].astype("f4") / n
    c = lambda h: np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], "f4"); k = np.clip((y - .2) / .6, 0, 1)[..., None]; g = c(ust) * (1 - k) + c(alt_) * k
    p = np.clip(1 - np.hypot((x - .36) / .13, (y - .36) / .085), 0, 1)[..., None] ** .7; g = g * (1 - .75 * p) + 255 * .75 * p
    im = Image.fromarray(np.clip(g, 0, 255).astype("u1")).convert("RGBA"); im.putalpha(m); h = Image.new("RGBA", (n, n), ust); h.putalpha(m.filter(ImageFilter.GaussianBlur(r * s * .16)).point(lambda q: int(q * .55))); h.alpha_composite(im)
    _KB[r, ust] = h.resize((n // s, n // s), Image.LANCZOS); return _KB[r, ust]
def kalpler(t, h):
    im = Image.new("RGBA", (980, 520)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 979, 519], 60, fill=(16, 8, 28, 215), outline=(255, 194, 26, 255), width=5); asama = 0 if t < h[1] else 1 if t < h[2] else 2
    at = lambda q: 1 + .16 * max(0, math.sin((t * 1.6 + q) % 1 * math.pi * 2)) ** 3
    for i, (x, r) in enumerate([(170, 82), (490, 122), (810, 82)]):
        ana = i == 1; durdu = ana and asama == 2; aktif = asama == 2 and not ana or (ana if asama else not ana)
        k = kalp_im(r, "#A39AA8", "#5D5563") if durdu else kalp_im(r, "#5FC0FF", "#0B4FD6") if aktif else kalp_im(r, "#49577F", "#28304F"); o = 1 if durdu else at(0 if ana else .3) if aktif else 1
        k = k.resize((int(k.width * o), int(k.height * o)), Image.BILINEAR); im.alpha_composite(k, (int(x - k.width / 2), int(180 - k.height / 2)))
        d.text((x, 352), "STOPPED" if durdu else "BODY" if ana else "GILL HEART", font=fnt(48 if ana else 36), fill="#FF6A4D" if durdu else YEL if aktif else "#B9AEC4", anchor="mm")
    P = []
    for px in range(40, 941, 3):
        u = (px / 300 - t * 1.6) % 1; e = 0 if asama == 2 else -12 * math.exp(-((u - .25) / .03) ** 2) + 16 * math.exp(-((u - .42) / .012) ** 2) - 62 * math.exp(-((u - .46) / .014) ** 2) + 24 * math.exp(-((u - .5) / .013) ** 2) - 14 * math.exp(-((u - .7) / .05) ** 2); P.append((px, 450 + e))
    d.line(P, fill="#FF6A4D" if asama == 2 else "#5FC0FF", width=6, joint="curve"); return im
def rozet():
    """ust kosedeki kanal rozeti: maskot + BH TV"""
    s = 3; im = Image.new("RGBA", (350 * s, 124 * s)); d = ImageDraw.Draw(im); d.rounded_rectangle([40*s, 14*s, 347*s, 110*s], 48*s, fill=PUR, outline=YEL, width=5*s); d.text((136*s, 61*s), "BH", font=fnt(56*s), fill=YEL, anchor="lm")
    x = 136*s + fnt(56*s).getlength("BH") + 14*s; d.rounded_rectangle([x, 33*s, x + 92*s, 91*s], 14*s, fill=ORA); d.text((x + 46*s, 61*s), "TV", font=fnt(44*s), fill="white", anchor="mm")
    d.ellipse([2*s, 2*s, 122*s, 122*s], fill=YEL, outline=PUR, width=5*s); m = Image.open(f"{KOK}/logo.png").convert("RGBA").resize((104*s, 104*s), Image.LANCZOS); im.alpha_composite(m, (10*s, 8*s)); return im.resize((350, 124), Image.LANCZOS)
def koy(fr, im, cx, y, a=1., ol=1.):
    if ol != 1: im = im.resize((max(1, int(im.width*ol)), max(1, int(im.height*ol))), Image.BILINEAR)
    A = np.asarray(im); x = int(cx - A.shape[1] / 2); y = int(y); x0, y0 = max(0, x), max(0, y); A = A[y0-y:y0-y+H-y0, x0-x:x0-x+W-x0]; b = fr[y0:y0+A.shape[0], x0:x0+A.shape[1]]; m = A[..., 3:4].astype("f4") / 255 * a; b[:] = (b * (1 - m) + A[..., :3] * m).astype("u1")

def yap(v, sahte=False):
    M = v["text"]; ses = f"{CIK}/ses.wav"; uy = 1.
    if sahte:
        K = M.split(); T = []; t = .1
        for k in K: u = .12 + .045 * len(k); T.append([t, t + u]); t += u + (.25 if k[-1] in ".?:" else .03)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=220:d={t}", ses], check=True)
    else:
        hz = f"{KOK}/ses/{v['id']}.wav"   # hazir ses varsa kota harcanmaz
        if os.path.exists(hz): open(ses, "wb").write(open(hz, "rb").read())
        else: seslendir(M, ses)
        K, T, uy = hizala(M, ses)
    if uy < .93: raise RuntimeError("ses metinle uyusmuyor, video yapilmadi")
    son = T[-1][1] + .9; an = lambda p: T[yer(M, K, p)][0]
    B = [an(s["from"]) for s in v["shots"]]; B[0] = 0.; B.append(son)
    V = [None] * len(v["shots"]) if sahte or all("clip" in s for s in v["shots"]) else sec(v); kap = []; ALT = {}
    for i in range(len(v["shots"])):
        k = f"{CIK}/k{i}.mp4"
        if sahte: subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=1080x1920:r=30:d=8,hue=h={i*40}", k], check=True)
        elif "clip" in v["shots"][i]:
            ad = v["shots"][i]["clip"][0]; k = f"{CIK}/src_{ad}"
            if not os.path.exists(k):
                so = v["sources"][ad]; ub = [so.get("url"), so.get("alt")]
                if so.get("pixabay"):
                    vs = requests.get("https://pixabay.com/api/videos/", params={"key": os.environ["PIXABAY_API_KEY"].strip(), "id": so["pixabay"]}, timeout=60).json()["hits"][0]["videos"]; ub = [max(vs.values(), key=lambda x: x["width"])["url"]]
                for u in filter(None, ub):
                    r = requests.get(u, headers={"User-Agent": "BeastonishBot/1.0 (https://github.com/ruzgar58/fut10-bot)"}, timeout=180)
                    if r.status_code == 200: open(k, "wb").write(r.content); break
                print("kaynak", ad, r.status_code, len(r.content))
            u = v["shots"][i]["clip"][1]; d = B[i+1] - B[i] + .3; ham = k; k = f"{CIK}/k{i}.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(u), "-i", ham, "-t", f"{d:.2f}", "-an", "-r", "30", "-vf", "scale=-2:'max(1080,ih)':flags=lanczos,unsharp=5:5:0.35,eq=contrast=1.10:saturation=1.22:gamma=1.02", "-c:v", "libx264", "-preset", "fast", "-crf", "14", k], check=True)
        else: indir(V[i], k); print("cekim", i, V[i]["url"], V[i]["user"]["name"])
        c = cv2.VideoCapture(k); fps = c.get(5) or 30; n = c.get(7) or 1; ihtiyac = (B[i+1] - B[i]) * fps; kap.append([c, fps, 0 if "clip" in v["shots"][i] else max(0, min((n - ihtiyac) / 2, n * .3)), n, -1, None])
        cr = v["sources"][v["shots"][i]["clip"][0]]["credit"] if "clip" in v["shots"][i] else ""
        if cr: f_ = fnt(26); im = Image.new("RGBA", (int(f_.getlength("Clip: " + cr)) + 12, 44)); ImageDraw.Draw(im).text((6, 6), "Clip: " + cr, font=f_, fill=(255, 255, 255, 215), stroke_width=2, stroke_fill=(0, 0, 0, 160)); ALT[i] = im
    # altyazi gruplari
    G = []; g = []
    for i, k in enumerate(K):
        g.append(i)
        if len(g) == 3 or k[-1] in ".?!,:" or sum(len(K[q]) for q in g) > 15: G.append(g); g = []
    if g: G.append(g)
    kes = {}
    def alt(gi, akt):
        if (gi, akt) not in kes: kes[gi, akt] = yazi([(K[q].upper().rstrip(".,:"), YEL if q == akt else "white") for q in G[gi]], 104)
        return kes[gi, akt]
    hook = [yazi([(s, YEL if i else "white")], 190) for i, s in enumerate(v["hook"])]; ROZET = rozet(); yy = np.linspace(0, 1, H, dtype="f4")[:, None, None]; GOLGE = 1 - .42 * np.clip(1 - yy / .30, 0, 1) - .35 * np.clip((yy - .62) / .38, 0, 1)
    h = v.get("hearts"); hz = [an(h["from"]), an(h["main"]), an(h["stop"]), an(h["to"])] if h else None
    E = [(an(l["from"]), an(l["to"]), etiket(l["text"], l["color"])) for l in v.get("labels", [])]; kend = B[1]
    muzik(son, f"{CIK}/muzik.wav"); efekt(son, B[1:-1], [0.] + (hz[:3] if hz else []) + [e[0] for e in E], f"{CIK}/efekt.wav")
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", ses, "-i", f"{CIK}/muzik.wav", "-i", f"{CIK}/efekt.wav", "-filter_complex",
        "[1:a]aresample=44100,highpass=f=70,loudnorm=I=-15:TP=-1.5,apad,asplit[a][s];[2:a]volume=-21dB[m];[m][s]sidechaincompress=threshold=0.05:ratio=3:release=300[md];[3:a]volume=-15dB[e];[a][md][e]amix=inputs=3:normalize=0:duration=shortest,alimiter=limit=0.89[o]",
        "-map", "0:v", "-map", "[o]", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{son:.3f}", "-movflags", "+faststart", f"{CIK}/video.mp4"], stdin=subprocess.PIPE)
    si = 0
    for fi in range(int(son * FPS)):
        t = fi / FPS
        while si < len(B) - 2 and t >= B[si+1]: si += 1
        c = kap[si]; hedef = int(c[2] + (t - B[si]) * c[1]); hedef = hedef if hedef < c[3] - 1 else int(c[3]) - 2 - (hedef - int(c[3]) + 2) % max(1, int(c[3]) - 2)
        if hedef < c[4]: c[0].set(cv2.CAP_PROP_POS_FRAMES, hedef); c[4] = hedef - 1
        while c[4] < hedef:
            ok, x = c[0].read(); c[4] += 1
            if ok: c[5] = x
            else: break
        x = c[5]; hh, ww = x.shape[:2]; ol = max(W / ww, H / hh) * (1.01 + .06 * (t - B[si]) / max(.1, B[si+1] - B[si])); cl = ((v["shots"][si].get("clip") or [0, 0, .5]) + [1, .5])[:5]; mx = cl[2]; my = cl[4]; ol *= cl[3]; arka = None
        if cl[3] < 1:   # hayvanin tamami gorunsun: arkada bulanik dolgu, onde genis kadraj
            k = cv2.resize(x, (ww // 8, hh // 8), interpolation=cv2.INTER_AREA); o2 = max(270 / k.shape[1], 480 / k.shape[0]); k = cv2.resize(k, None, fx=o2, fy=o2); a0, b0 = (k.shape[0] - 480) // 2, (k.shape[1] - 270) // 2
            arka = cv2.resize(cv2.GaussianBlur(k[a0:a0+480, b0:b0+270], (0, 0), 9), (W, H)); arka = cv2.convertScaleAbs(arka, alpha=.6); uy_ = int(my * H - hh * ol / 2); A = np.float32([[ol, 0, min(0, max(W - ww*ol, W/2 - ww*ol*mx))], [0, ol, uy_]]); y0, y1 = max(0, uy_ + 1), min(H, int(uy_ + hh * ol) - 1)
            on = cv2.warpAffine(x, A, (W, H), flags=cv2.INTER_AREA); arka[y0:y1] = on[y0:y1]; cv2.line(arka, (0, y0), (W, y0), (26, 194, 255), 6); cv2.line(arka, (0, y1), (W, y1), (26, 194, 255), 6); fr = cv2.cvtColor(arka, cv2.COLOR_BGR2RGB)
        else:
            A = np.float32([[ol, 0, min(0, max(W - ww*ol, W/2 - ww*ol*mx))], [0, ol, min(0, max(H - hh*ol, H/2 - hh*ol*my))]]); fr = cv2.cvtColor(cv2.warpAffine(x, A, (W, H), flags=cv2.INTER_LINEAR), cv2.COLOR_BGR2RGB)
        fr = (fr * GOLGE).astype("u1"); koy(fr, ROZET, 44 + ROZET.width / 2, 120)
        if si in ALT: koy(fr, ALT[si], 50 + ALT[si].width / 2, 246)
        if t < kend:
            q = min(1, t / .18); o_ = 1 + .25 * (1 - q)
            for i, im in enumerate(hook): koy(fr, im, W/2, 330 + i * 215, 1, o_)
        if hz and hz[0] <= t < hz[3]: koy(fr, kalpler(t, hz), W/2, 290, min(1, (t - hz[0]) / .15, (hz[3] - t) / .15))
        for a, b, im in E:
            if a <= t < b: koy(fr, im, W/2, 380, 1, 1 + .2 * (1 - min(1, (t - a) / .12)))
        gi = max([i for i, g in enumerate(G) if T[g[0]][0] <= t + .03] or [0]); g = G[gi]
        if t < T[g[-1]][1] + .35:
            akt = max([q for q in g if T[q][0] <= t + .03] or [g[0]]); im = alt(gi, akt); koy(fr, im, W/2, 1230, 1, 1 + .1 * (1 - min(1, max(0, t - T[g[0]][0]) / .1)))
        p.stdin.write(fr.tobytes())
    p.stdin.close(); assert p.wait() == 0
    json.dump({"sure": son, "uyum": uy, "ses": SES, "kaynak": [{"url": x["url"], "kisi": x["user"]["name"]} for x in V if x]}, open(f"{CIK}/bilgi.json", "w"), indent=1)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{CIK}/video.mp4", "-vf", f"fps=24/{son},scale=270:480,tile=8x3", "-frames:v", "1", f"{CIK}/kontrol.jpg"], check=True); print("tamam", round(son, 1), "sn")

if __name__ == "__main__": yap(json.load(open(f"{KOK}/videos/{sys.argv[1]}.json")), "--sahte" in sys.argv)
