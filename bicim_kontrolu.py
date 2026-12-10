"""Kaynak ve hedef metinlerin biçim öğelerini karşılaştırır."""

import argparse
import csv
import re
from pathlib import Path


ETIKET = re.compile(r"<[^<>\r\n]+>")
YER_TUTUCU = re.compile(
    r"\$\{[^{}\r\n]+\}|\{[^{}\r\n]+\}|%(?:\d+\$)?[sdifouxX]"
    r"|\\(?:[nrt]|x[0-9a-fA-F]{2})|\[[A-Za-z_]+\d*\]"
)
TUS = re.compile(r"<(actionkey\w*)>(.*?)</\1>", re.DOTALL)
SAYI = re.compile(r"\d+(?:[.,]\d+)?")


def bicim(text):
    etiket_disinda = ETIKET.sub("", text)
    sayilar = SAYI.findall(YER_TUTUCU.sub("", etiket_disinda))
    return {
        "metin etiketleri": ETIKET.findall(text),
        "yer tutucular": YER_TUTUCU.findall(etiket_disinda),
        "tuş tanımları": TUS.findall(text),
        "sayılar": sorted(s.replace(",", ".") for s in sayilar),
        "satır sonları": text.count("\n"),
    }


def farklar(kaynak, hedef):
    if not hedef.strip() or "\x00" in hedef:
        return ["geçersiz hedef metin"]
    kaynak_parcalari = kaynak.split("|")
    hedef_parcalari = hedef.split("|")
    if len(kaynak_parcalari) != len(hedef_parcalari):
        return ["seçenek sayısı"]
    sonuc = []
    for sira, (eski, yeni) in enumerate(zip(kaynak_parcalari, hedef_parcalari), 1):
        if eski.strip() and not yeni.strip():
            sonuc.append(f"{sira}. seçenek boş")
        eski_bicim, yeni_bicim = bicim(eski), bicim(yeni)
        for alan, deger in eski_bicim.items():
            if deger != yeni_bicim[alan]:
                sonuc.append(f"{sira}. seçenek / {alan}")
    return sonuc


def main():
    komut = argparse.ArgumentParser(description=__doc__)
    komut.add_argument("dosya", type=Path, help="UTF-8 biçiminde TSV dosyası")
    args = komut.parse_args()
    sorunlu = 0
    kimlikler = set()
    try:
        with args.dosya.open(encoding="utf-8-sig", newline="") as dosya:
            satirlar = csv.reader(dosya, delimiter="\t", strict=True)
            if next(satirlar, None) != ["kimlik", "kaynak", "hedef"]:
                raise ValueError("Beklenen sütun sırası kimlik, kaynak, hedef.")
            for satir in satirlar:
                if len(satir) != 3:
                    raise ValueError(f"{satirlar.line_num}. satırda üç alan bekleniyor.")
                kimlik, kaynak, hedef = satir
                if not kimlik.strip() or kimlik in kimlikler:
                    raise ValueError(f"{satirlar.line_num}. satırda kimlik boş veya tekrarlanmış.")
                kimlikler.add(kimlik)
                bulunan = farklar(kaynak, hedef)
                if bulunan:
                    sorunlu += 1
                    print(f"{kimlik} — {', '.join(bulunan)}")
    except (OSError, UnicodeError, ValueError, csv.Error) as hata:
        print(f"Dosya okunamadı. {hata}")
        return 2
    print(f"{len(kimlikler)} kayıt incelendi. {sorunlu} kayıtta biçim farkı var.")
    return int(sorunlu != 0)


if __name__ == "__main__":
    raise SystemExit(main())
