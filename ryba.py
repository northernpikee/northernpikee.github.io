#!/usr/bin/python3
"""Ryba dnia.
  ./ryba.py dodaj                      wszystkie zdjecia z folderu nowe/ (nazwa pliku = nazwa ryby)
  ./ryba.py dodaj foto.jpg "Nazwa, common name" [DD.MM.RRRR]
  ./ryba.py wyniki MM.RRRR obrazek.png
Bez daty bierze kolejny dzien po ostatniej rybie. Niczego nie commituje ani nie wysyla."""
import datetime as D, html, os, re, shutil, sys
from pathlib import Path
try: from PIL import Image, ImageOps
except ImportError:  # srodowisko condy bez Pillow: odpal systemowym Pythonem
    if os.path.realpath(sys.executable) == os.path.realpath('/usr/bin/python3'): sys.exit('STOP: brakuje Pillow (sudo apt install python3-pil)')
    os.execv('/usr/bin/python3', ['/usr/bin/python3', os.path.abspath(__file__)] + sys.argv[1:])

R = Path(__file__).resolve().parent
INDEX, LISTA, TAB, NOWE = R/'index.html', R/'sortedfish.txt', R/'tabelka.html', R/'nowe'
MIES = 'January February March April May June July August September October November December'.split()
EXT = {'.jpg', '.jpeg', '.png', '.webp'}
WPIS = re.compile(r'<dt> fish of the day (\d\d\.\d\d\.\d{4}) </dt>')

def stop(t): sys.exit('STOP: ' + t)
def data(s): return D.datetime.strptime(s, '%d.%m.%Y').date()
def klucz(n): return ' '.join(re.sub(r'[,(]', ' ', n.lower()).split()[:2])

def ostatnia():
    daty = [data(x) for x in WPIS.findall(INDEX.read_text())]
    if daty: return max(daty)
    for x in re.findall(r'\d\d\.\d\d\.\d{4}', LISTA.read_text(errors='replace')):
        try: daty.append(data(x))
        except ValueError: pass  # na liscie sa stare literowki w datach
    return max(daty)

def zmniejsz(src, dst, bok):
    im = ImageOps.exif_transpose(Image.open(src))
    if im.mode not in ('RGB', 'L'):
        im = im.convert('RGBA'); tlo = Image.new('RGB', im.size, 'white'); tlo.paste(im, mask=im.split()[3]); im = tlo
    im.thumbnail((bok, bok)); im.save(dst, 'JPEG', quality=85)

def archiwizuj():
    """Przenosi miesiac z index.html do RRRR/MM/ i dopisuje go w tabelce."""
    s = INDEX.read_text(); d = data(WPIS.search(s)[1])
    kat = R/f'{d:%Y}'/f'{d:%m}'; strona = kat/f'{d:%m.%Y}.html'
    if strona.exists(): stop(f'{strona.relative_to(R)} juz istnieje, nie nadpisuje')
    a, b = s.index('<dl>') + 4, s.index('</dl>'); srodek = s[a:b]
    foty = re.findall(r'src="([^"/]+)"', srodek)
    brak = [f for f in foty if not (R/f).exists()]
    if brak: stop('brakuje zdjec: ' + ', '.join(brak))
    kat.mkdir(parents=True, exist_ok=True)
    glowa = s[:a].replace('href="styles.css"', 'href="../../styles.css"')
    strona.write_text(glowa + srodek + f'''</dl>
	<!-- wyniki -->
	<a href="../../tabelka.html">History</a>
    </main>
    <footer>
        <p>&copy; {d:%Y} catfisher </p>
    </footer>
</body>
</html>
''')
    for f in foty: shutil.move(R/f, kat/f)
    INDEX.write_text(s[:a] + '\n\n\t    ' + s[b:])
    t = TAB.read_text(); link = f"<dd> <a href='{d:%Y/%m/%m.%Y}.html'>{MIES[d.month-1]}</a></dd>\n"
    if f'{d:%m.%Y}.html' not in t:
        if not re.search(rf'<dt>\s*{d.year}\s*</dt>', t): link = f'<br>\n<dt> {d.year} </dt>\n' + link
        t = t.replace('<a href=index.html>', link + '\n<a href=index.html>'); TAB.write_text(t)
    print(f'zamkniety miesiac {d:%m.%Y}: {len(foty)} zdjec przeniesionych')

def dodaj(foto, nazwa, kiedy=None):
    nazwa = ' '.join(nazwa.split()); d = kiedy or ostatnia() + D.timedelta(1)
    if not foto.is_file(): stop(f'nie ma pliku {foto}')
    if d <= ostatnia(): stop(f'{d:%d.%m.%Y} nie jest po ostatniej rybie ({ostatnia():%d.%m.%Y})')
    if len(nazwa.split()) < 2: stop(f'"{nazwa}": podaj pelna nazwe lacinska')
    for l in LISTA.read_text(errors='replace').splitlines():
        if l.strip() and klucz(l) == klucz(nazwa): stop(f'ta ryba juz byla: {l.strip()}')
    try: Image.open(foto).verify()
    except Exception: stop(f'{foto.name} nie otwiera sie jako zdjecie')
    m = WPIS.search(INDEX.read_text())
    if m and data(m[1]).replace(day=1) != d.replace(day=1): archiwizuj()
    plik = f'{d:%d%m}.jpg'
    if (R/plik).exists(): stop(f'{plik} juz istnieje')
    zmniejsz(foto, R/plik, 1600)
    s = INDEX.read_text(); shutil.copy(INDEX, R/'prv.html')
    wpis = f'''<dl>
            <dt> fish of the day {d:%d.%m.%Y} </dt> 
                  <dd> {html.escape(nazwa, quote=False)} </dd> 
                  <dd> <img src="{plik}" alt="fish" width="60%"></dd> 
                  <br> '''
    INDEX.write_text(s.replace('<dl>', wpis, 1))
    stara = LISTA.read_text(errors='surrogateescape')
    with LISTA.open('a') as f: f.write(('' if stara.endswith('\n') else '\n') + f'{nazwa}, {d:%d.%m.%Y}\n')
    print(f'{d:%d.%m.%Y}  {nazwa}')

def wyniki(mr, obraz):
    m, r = mr.split('.'); strona = R/r/m/f'{mr}.html'
    if not strona.exists(): stop(f'nie ma strony {r}/{m}/{mr}.html')
    t = strona.read_text()
    if '<!-- wyniki -->' not in t: stop('ta strona ma juz wyniki albo byla robiona recznie')
    zmniejsz(obraz, strona.parent/f'{mr}.jpg', 2000)
    h = f'<h2> fish of the {MIES[int(m)-1]} results </h2>\n\t<img src="%s" alt="elections" width="60%%">'
    strona.write_text(t.replace('<!-- wyniki -->', h % f'{mr}.jpg'))
    s = INDEX.read_text()
    s, n = re.subn(r'<h2> fish of the \w+ results </h2>\s*<img [^>]*>', lambda _: h % f'{r}/{m}/{mr}.jpg', s, count=1)
    if not n: stop('nie znalazlem miejsca na wyniki w index.html')
    INDEX.write_text(s); print('wyniki wstawione')

a = sys.argv[1:]
if a == ['dodaj']:
    foty = sorted((p for p in NOWE.glob('*') if p.suffix.lower() in EXT), key=lambda p: p.stat().st_mtime) if NOWE.is_dir() else []
    if not foty: stop('folder nowe/ jest pusty')
    for p in foty:
        dodaj(p, p.stem); (NOWE/'dodane').mkdir(exist_ok=True); shutil.move(p, NOWE/'dodane'/p.name)
elif len(a) in (3, 4) and a[0] == 'dodaj': dodaj(Path(a[1]), a[2], data(a[3]) if len(a) == 4 else None)
elif len(a) == 3 and a[0] == 'wyniki': wyniki(a[1], Path(a[2]))
else: print(__doc__)
