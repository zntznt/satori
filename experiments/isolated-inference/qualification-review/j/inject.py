"""Run from j/. No edits to snapshot; stage gates on independent sentinel names."""
import shutil
from pathlib import Path
src=Path('instrumented/src')
if not src.exists(): shutil.copytree('base/blood','instrumented')
for name,edges in {
 'ledger':{38:'$name-written',39:'$name-fileSynced',40:'$name-linked',41:'$name-unlinked',42:'$name-dirSynced'},
 'controller':{69:'entry',32:'launch',34:'exchange',46:'post',58:'return'}
}.items():
 target=src/(name+'.blood')
 lines=Path('base/blood/src',target.name).read_text().splitlines(True)
 for line,edge in sorted(edges.items(),reverse=True):
    lines.insert(line, f'    gateJ(dir, "{edge}")?\n')
 if name=='ledger':
    lines.append("""
fn gateJ(dir: str, edge: str) needs { std.sys.Fs } fails { std.sys.IoError } {
    let marker = "$dir/gate-$edge"
    if std.sys.Fs.exists(marker)? {
        std.sys.Fs.remove(marker)?
        while std.sys.Fs.exists("$dir/stop")? { }
    }
}
""")
 target.write_text(''.join(lines))
