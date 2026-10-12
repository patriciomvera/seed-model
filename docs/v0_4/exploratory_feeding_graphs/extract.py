"""Rebuild the compact feeding data from the pinned, committed playback records."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root',type=Path,default=HERE.parents[2])
    args=parser.parse_args()
    target=HERE/'feeding_events.json'
    data=json.loads(target.read_text())
    root=args.repo_root/data['source_view_directory']
    worlds=[]
    for item in data['sources']:
        raw=(root/item['file']).read_bytes()
        digest=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        if digest != item['blob_sha']:
            raise ValueError(f"Source blob changed: {item['file']}")
        html=raw.decode('utf-8')
        start=html.index('const DATA=')+len('const DATA=')
        end=html.index(';const REPS',start)
        source=json.loads(html[start:end])
        assert len(source)==4
        for w in source:
            assert len(w['trace'])==1024
            terminal=[None]*len(w['roles'])
            events=[]
            for t,row in enumerate(w['trace'],1):
                for i,o in enumerate(row['organisms']):
                    if o['terminal'] and terminal[i] is None:terminal[i]=t
                    events.extend([t,w['roles'][i],prey] for prey in o['fed_ids'])
            worlds.append(dict(case_id=w['case_id'],condition=w['condition'],roles=w['roles'],
                               terminal_steps=terminal,
                               final_energy=[o['energy'] for o in w['trace'][-1]['organisms']],events=events))
    data['worlds']=sorted(worlds,key=lambda w:(w['case_id'],w['condition']))
    target.write_text(json.dumps(data,indent=2)+'\n')
    print(f'Rebuilt {len(worlds)} worlds from {len(data["sources"])} verified source blobs.')


if __name__=='__main__':main()
