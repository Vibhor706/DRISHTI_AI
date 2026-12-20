from pathlib import Path
import re
def test_claims():
 for f in [*Path('web').glob('*.*'),Path('README.md'),*Path('.').glob('*REPORT*.md'),Path('RESULTS.md')]:
  if f.suffix not in ('.js','.md','.html','.css'):continue
  assert not re.search(r'\bsafe to cross\b|\bguaranteed\b|accuracy.{0,16}\d+(?:\.\d+)?%|\d+(?:\.\d+)?%\s+accuracy',f.read_text(encoding='utf8'),re.I), f
