# Sprite motion review

[English](README.md) · [简体中文](README.zh-CN.md) · Deutsch

Ich nutze einen Roboter-Laufzyklus mit sechs Frames, um vier Dinge zu prüfen, die mir mit bloßem Auge entgehen können. Schaut der Roboter in die richtige Richtung? Laufen die Posen in der richtigen Reihenfolge ab, auch wenn die Schleife neu beginnt? Spiegelt der Lauf nach links den Lauf nach rechts? Bleibt ein aufgesetzter Fuß ruhig auf dem Boden?

![The three robot walks, facing right and left, at native size and 3× zoom](contact-sheet.png)

Ich nutze `steady` als Referenz. In der linken Reihe von `reversed` zeigt die Nase zwar nach links, aber die Posen laufen rückwärts ab. In `slide` habe ich die aufgesetzte türkise Zehe in Frame 1 verschoben. Die orange Nase, die Messingniete und die zwei Zehenfarben sind die Orientierungspunkte, die der Checker liest. [Die Posentabelle und die Fußmessungen stehen in answers.md.](answers.md)

## Einen Lauf prüfen

Ich habe diese Befehle unter macOS im Wurzelverzeichnis des Repositorys mit Python 3.9.6 und Pillow 11.3.0 ausgeführt. Standardmäßig nutzen sie `/usr/bin/python3`. Wenn meine Pillow-Installation in einer anderen Python-Umgebung liegt, setze ich vorher die Umgebungsvariable `PYTHON` auf diesen Interpreter.

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/steady
```

Für die 12 Frames bekomme ich `PASS steady` und Exit-Code 0. Um zu sehen, wie der Checker die verschobene Zehe erkennt, führe ich dieselbe Prüfung für `slide` aus.

```sh
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py check frames/slide
```

Ich bekomme vier Befunde und Exit-Code 1. Der erste ist `SLIDE right 0->1 near 2 px`. Innerhalb des Frames wandert die Zehe von Spalte 12 nach 13, während der Roboter ein Pixel nach rechts vorrückt. Auf dem Boden wandert die Zehe von Spalte 12 nach 14. Ein unlesbarer oder ungültiger Frame führt zu Exit-Code 2.

## Das Beispiel neu zeichnen

Für die 36 Frames und das Contact Sheet nutze ich ein neues temporäres Verzeichnis. Diese Zeilen führe ich in derselben Shell aus.

```sh
work=$(mktemp -d)
"${PYTHON:-/usr/bin/python3}" -B draw-frames.py "$work/frames"
"${PYTHON:-/usr/bin/python3}" -B contact-sheet.py sheet "$work/frames" "$work/review.png"
```

## Tests ausführen

```sh
tests/run.sh
```

Diese Messwerte nutze ich für diese Palette, diese sechs Posen in Seitenansicht und ein Pixel Fortbewegung pro Frame. Ob Menschen einen der beiden Fehler ohne Hilfe erkennen, habe ich nicht getestet.
