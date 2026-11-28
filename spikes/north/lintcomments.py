# Code swallowed by a comment (a comment pasted mid-line eats the statements after it; hit 5 times): lists comments
# that hold calls like '; atmos.move_sun(...)'. Run before every render round: python3 lintcomments.py
import re, glob, io, tokenize, os
os.chdir(os.path.dirname(os.path.abspath(__file__))); bad = 0
for f in sorted(glob.glob('*.py')):
    for tok in tokenize.generate_tokens(io.StringIO(open(f).read()).readline):
        if tok.type == tokenize.COMMENT and tok.line[:tok.start[1]].strip() and (re.search(r"[;=]\s*[A-Za-z_][\w\.]*\(.*\)", tok.string) and re.search(r"\b\w+\.\w+\(", tok.string) or re.search(r";\s*[\w\.]+(\[[^\]]*\])*\s*[-+*/]?=\s*\S", tok.string)):   # a call, or an assignment after a semicolon
            print(f'{f}:{tok.start[0]}: {tok.string[:140]}'); bad += 1
print('LINT', 'OK' if not bad else f'{bad} suspicious comments')
