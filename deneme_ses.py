import base64, json, os, re, sys, traceback
import fut10 as F
os.makedirs("/tmp/ses", exist_ok=True)
M = [
 "Doksan artı iki. Skor bir bir. Üçe iki kontradasın, top sende.",
 "Üç seçeneğin var. A: hemen şut çek. Be: ortayı aç. Ce: topu sürmeye devam et.",
 "Üç saniyen var. Karar ver!",
 "Şutu seçtiysen, stoper tam önünde. Top ona çarpar, atak biter.",
 "Ortayı seçtiysen, top havadayken savunma yerleşir. Avantajın kaybolur.",
 "Doğru cevap: Ce. Ar iki'ye basılı tut, topu stoperin üstüne sür. O sana çıktığı an, arkası boşalır.",
 "İşte o an Üçgen'e bas, ara pası boşluğa bırak. Arkadaşın kaleciyle karşı karşıya. Daire'yle bitir. Gol!",
 "Kural basit: önce stoperi üstüne çek, sonra pası ver. Sen hangisini seçmiştin? Yorumlara yaz.",
 "Ef Si yirmi yedi coin, Vikend Lig bust ve div kasma için: futjeton nokta net.",
]
TON = ("Read aloud in natural, native Turkish. Voice: confident adult football commentator, tense and energetic, "
       "brisk pace, short pauses. Read only the text after the colon:\n")
kayit = []
for i, m in enumerate(M):
    try:
        g = {"contents": [{"parts": [{"text": TON + m}]}], "generationConfig": {"responseModalities": ["AUDIO"],
             "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}}}}
        r = F.gemini_istek(F.model_sec("tts"), g)
        p = r["candidates"][0]["content"]["parts"][0]["inlineData"]
        hiz = int((re.findall(r"rate=(\d+)", p.get("mimeType", "")) or [24000])[0])
        pcm = F.sessizlik_kirp(base64.b64decode(p["data"]))
        yol = f"/tmp/ses/s{i}.wav"; F.wav_yaz(yol, pcm, hiz)
        k = {"i": i, "sure": len(pcm)/2/hiz, "metin": m}
        try:
            b = base64.b64encode(open(yol, "rb").read()).decode()
            t = F.gemini_istek(F.model_sec("metin"), {"contents": [{"parts": [
                {"inlineData": {"mimeType": "audio/wav", "data": b}},
                {"text": "Transcribe this Turkish audio exactly as spoken. Return JSON only: {\"words\":[{\"w\":\"word\",\"s\":start_seconds,\"e\":end_seconds}]} with timestamps to 0.01 s."}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
            k["yazi"] = t["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            k["yazi_hata"] = str(e)[:300]
        kayit.append(k)
    except Exception as e:
        kayit.append({"i": i, "hata": str(e)[:300]})
json.dump(kayit, open("/tmp/ses/kayit.json", "w"), ensure_ascii=False, indent=1)
