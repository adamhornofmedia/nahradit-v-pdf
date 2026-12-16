# Nahradit v PDF

Malá aplikace pro macOS, která v PDF nahradí zadaný text jiným textem. Obrázky a grafiku nechá být.

## Instalace

Potřebuješ Mac s Apple Silicon (M1 a novější) a macOS 11 nebo novější.

1. Stáhni ZIP z [Releases](../../releases/latest) a rozbal ho.
2. Přetáhni `Nahradit v PDF.app` do složky Aplikace a otevři ji.
3. macOS ji napoprvé zablokuje, protože není podepsaná u Applu. Povol ji v *Nastavení systému → Soukromí a zabezpečení → Přesto otevřít*.

## Použití

Spusť aplikaci a vyber PDF, nebo PDF přetáhni na její ikonu. Pak zadej hledaný text, náhradu a místo uložení.

Z terminálu (vyžaduje Python 3.9+ a `pip install pymupdf`):

```sh
python3 pdf_nahrad.py soubor.pdf "starý" "nový" -o vystup.pdf -i
```

`-i` ignoruje velikost písmen.

## Omezení

- Nenajde text v naskenovaném PDF ani text rozdělený na dva řádky.
- Text od nálezu do konce řádku se přepíše písmem Arial.
- Delší náhrada se nezalomí a může přetéct přes okraj.

## Sestavení

S nainstalovaným [uv](https://docs.astral.sh/uv/) spusť `./build.sh`. Výsledek bude ve složce `build/`.

## Licence

[GNU AGPL v3](LICENSE). Aplikace používá [PyMuPDF](https://github.com/pymupdf/PyMuPDF) a MuPDF od Artifex Software.
