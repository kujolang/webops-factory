"""Bounded static-site intake, deterministic checks and trusted patch operations."""
from html.parser import HTMLParser
from html import escape
from pathlib import Path
from itertools import islice
from urllib.parse import urlsplit, unquote
import hashlib, json, os, re, stat, tempfile

MAX_FILES=120
MAX_BYTES=8_000_000
MAX_ENTRIES=4096
MAX_DEPTH=32
EXTENSIONS={'.html','.css','.svg','.png','.jpg','.jpeg','.webp','.ico','.txt','.xml'}

def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            if isinstance(value, str):
                f.write(value)
            else:
                # Preserve exact pretty-printed receipts without building a
                # second full copy of the report (or a list of all tokens).
                tokens = json.JSONEncoder(indent=2, ensure_ascii=False).iterencode(value)
                while chunk := ''.join(islice(tokens, 2048)):
                    f.write(chunk)
                f.write('\n')
        os.replace(tmp,path)
    finally:
        if Path(tmp).exists():Path(tmp).unlink()
    return path

def read(p):return json.loads(Path(p).read_text())
def fingerprint(path):
    digest=hashlib.sha256()
    size=0
    with Path(path).open('rb') as file:
        for block in iter(lambda:file.read(65536), b''):
            size+=len(block)
            digest.update(block)
    return digest.hexdigest(),size

def sha(p):return fingerprint(p)[0]
def confined(root,relative):
    root=Path(root).resolve();p=Path(relative)
    if p.is_absolute() or '..' in p.parts:raise ValueError('Path escapes root')
    current=root
    for part in p.parts:
        current=current/part
        if current.is_symlink():raise ValueError('Symlinks are not allowed')
    p=(root/p).resolve()
    if p==root or not p.is_relative_to(root):raise ValueError('Path escapes root')
    return p

class Tags(HTMLParser):
    # Only audit callers opt into filtering. Preserve arbitrary fragment targets.
    audit_tags = frozenset(("html", "title", "meta", "link", "a", "img",
                            "h1", "h2", "h3", "h4", "h5", "h6"))

    def __init__(self, text, *, audit_only=False):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.ends = []
        self.audit_only = audit_only
        # Parser positions advance in source order. Keep just the current LF
        # boundary, preserving CRLF and Unicode separators in source offsets.
        self.line = 1
        self.start = 0
        self.breaks = re.finditer("\n", text)
        self.feed(text)
        del self.breaks

    def position(self):
        line, col = self.getpos()
        if line > self.line:
            self.start = next(islice(self.breaks, line - self.line - 1, None)).end()
            self.line = line
        return self.start + col

    def handle_starttag(self, tag, attrs):
        if self.audit_only and tag not in self.audit_tags and not any(k == "id" for k, _ in attrs):
            return
        self.tags.append(dict(tag=tag, attrs=dict(attrs), start=self.position(), raw=self.get_starttag_text()))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if not self.audit_only or tag == "title":
            self.ends.append(dict(tag=tag, start=self.position()))


class StaticMarkup(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag in {'script','iframe','object','embed','base','foreignobject'} or (
            tag=='meta' and any(key=='http-equiv' for key,_ in attrs)
        ):
            raise ValueError('Active HTML is outside the static-site contract')
        if any(key.startswith('on') for key,_ in attrs):
            raise ValueError('Inline event handlers are outside the contract')

    handle_startendtag = handle_starttag


def intake(source,destination,*,inventory_only=False):
    # Keep each path component bound to its opened directory while snapshotting.
    directory_flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    file_flags=os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW
    files=[]
    total=0
    entries=0

    def collect(directory,relative,depth):
        nonlocal entries,total
        if depth>MAX_DEPTH:raise ValueError('Site exceeds intake depth')
        with os.scandir(directory) as listing:
            for entry in listing:
                entries+=1
                if entries>MAX_ENTRIES:raise ValueError('Site exceeds intake entry count')
                if entry.name.startswith('.') or entry.name=='node_modules':continue
                path=relative/entry.name
                if entry.is_dir(follow_symlinks=False):
                    child=os.open(entry.name,directory_flags,dir_fd=directory)
                    try:collect(child,path,depth+1)
                    finally:os.close(child)
                    continue
                if not entry.is_file(follow_symlinks=False):
                    raise ValueError('Site entries must be regular files or directories: '+str(path))
                if path.suffix.lower() not in EXTENSIONS:
                    raise ValueError('Unsupported file: '+str(path))
                if len(files)>=MAX_FILES*(4 if inventory_only else 1):raise ValueError('Site exceeds intake bounds')
                remaining=MAX_BYTES-total
                with os.fdopen(os.open(entry.name,file_flags,dir_fd=directory),'rb') as file:
                    info=os.fstat(file.fileno())
                    if not stat.S_ISREG(info.st_mode):raise ValueError('Site entry changed type: '+str(path))
                    if info.st_size>remaining:raise ValueError('Site exceeds intake bounds')
                    data=file.read(info.st_size+1)
                    after=os.fstat(file.fileno())
                    if len(data)!=info.st_size or (
                        after.st_size,after.st_mtime_ns,after.st_ctime_ns
                    )!=(info.st_size,info.st_mtime_ns,info.st_ctime_ns):
                        raise ValueError('Site file changed during intake: '+str(path))
                total+=len(data)
                if path.suffix.lower() in {'.html','.svg'}:
                    StaticMarkup().feed(data.decode('utf-8'))
                files.append((path.as_posix(),data))

    if Path(source).is_symlink() or not Path(source).is_dir():raise ValueError('Site must be a real directory')
    directory=os.open(source,directory_flags)
    try:collect(directory,Path(),0)
    finally:os.close(directory)
    if not any(Path(name).suffix=='.html' for name,_ in files):raise ValueError('No HTML pages found')
    destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=False)
    manifest=[]
    for name,data in sorted(files):
        target=confined(destination,name)
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as file:file.write(data)
        manifest.append({'path':name,'sha256':hashlib.sha256(data).hexdigest()})
    return manifest

def local_target(root,file,href):
    u=urlsplit(href)
    if u.scheme or u.netloc or not u.path:return None
    path=unquote(u.path)
    target=(root/path.lstrip('/')) if path.startswith('/') else (root/Path(file).parent/path)
    target=target.resolve()
    if not target.is_relative_to(root.resolve()):return root/'__outside_scope__'
    if target.is_dir():target=target/'index.html'
    return target

def title_span(text,parsed):
    title=next((t for t in parsed.tags if t['tag']=='title'),None)
    if title is None:return None
    end=next((t['start'] for t in parsed.ends if t['tag']=='title' and t['start']>title['start']),None)
    if end is None:raise ValueError('Unclosed title')
    return title['start']+len(title['raw']),end

def head_end(text):
    end=next((t['start'] for t in Tags(text).ends if t['tag']=='head'),None)
    if end is None:raise ValueError('Missing head boundary')
    return end

def audit(root, *, on_page=None):
    root=Path(root);findings=[]
    resolved_root=root.resolve() if on_page else None
    def inspect_page(p):
        raw=p.read_bytes()
        # Preserve source offsets including CRLF.
        text=raw.decode('utf-8')
        file=p.relative_to(root).as_posix()
        source_hash=None
        ordinals={}
        broken_links={}
        destinations={}

        def add(kind,tag=None):
            nonlocal source_hash
            if source_hash is None:
                source_hash=hashlib.sha256(raw).hexdigest()
            ordinal=ordinals.get(kind,0)
            ordinals[kind]=ordinal+1
            key=f"{file}:{kind}:{ordinal}"
            fid=hashlib.sha256(key.encode()).hexdigest()[:12]
            findings.append({'id':fid,'file':file,'kind':kind,'tag':tag,'sourceSha256':source_hash,'severity':'error' if kind=='broken_link' else 'warning','label':{'title':'Page needs a title','description':'Page needs a search description','image_alt':'Image needs a text alternative','broken_link':'Internal link leads to a missing page'}[kind]})

        parsed=Tags(text, audit_only=True);tags=parsed.tags
        title=title_span(text,parsed)
        if title is None or not text[title[0]:title[1]].strip():add('title')
        metas=[t for t in tags if t['tag']=='meta' and str(t['attrs'].get('name','')).lower()=='description']
        if not metas or not str(metas[0]['attrs'].get('content') or '').strip():add('description',metas[0] if metas else None)
        for t in tags:
            if t['tag']=='img' and 'alt' not in t['attrs']:add('image_alt',t)
            if t['tag']=='a' and t['attrs'].get('href'):
                href=t['attrs']['href']
                # This page is audited from a static snapshot. Preserve a finding
                # for every link occurrence even when its destination is shared.
                u=urlsplit(href)
                if u.netloc or u.scheme or not u.path:continue
                if u.path not in broken_links:
                    target=local_target(root,file,href)
                    broken_links[u.path]=target is not None and not target.is_file()
                    if on_page and target is not None:
                        destinations[u.path]=target.relative_to(resolved_root).as_posix()
                if broken_links[u.path]:add('broken_link',t)
        if on_page:
            on_page(file,text,tags,title,destinations)

    for p in sorted(root.rglob('*.html')):
        inspect_page(p)
    return findings

def plain(value,maxlen):
    if not isinstance(value,str) or not value.strip() or len(value)>maxlen or any(ord(c)<32 for c in value) or '<' in value or '>' in value:raise ValueError('Invalid repair value')
    return value.strip()

def replace_attribute(raw,name,value):
    # Tokenize quoted attributes so text inside another value is never rewritten.
    token=re.compile(r"""\s+([^\s=/>]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>"'=`]+))?""")
    pos=re.match(r'<[^\s/>]+',raw).end()
    matches=[]
    while m:=token.match(raw,pos):
        pos=m.end()
        if m[1].lower()==name:matches.append(m)
    if not re.fullmatch(r'\s*/?>',raw[pos:]) or len(matches)>1:raise ValueError('Ambiguous attributes')
    quoted='"'+escape(value,quote=True)+'"'
    if not matches:return raw[:pos]+' '+name+'='+quoted+raw[pos:]
    m=matches[0]
    if m[2] is None:return raw[:m.end()]+'='+quoted+raw[m.end():]
    return raw[:m.start(2)]+quoted+raw[m.end(2):]

def apply(root,findings,edits):
    root=Path(root);byid={f['id']:f for f in findings};seen=set();changes={}
    if not isinstance(edits,list) or len(edits)>len(findings):raise ValueError('Invalid edit count')
    for edit in edits:
        if set(edit)!={'findingId','value','reason'}:raise ValueError('Invalid edit shape')
        fid=edit['findingId']
        if fid not in byid or fid in seen:raise ValueError('Unknown or duplicate finding')
        seen.add(fid);f=byid[fid];value=plain(edit['value'],240);plain(edit['reason'],600)
        path=confined(root,f['file']);text=path.read_bytes().decode('utf-8');tag=f['tag'];kind=f['kind']
        if sha(path)!=f['sourceSha256']:raise ValueError('Source changed since audit')
        if kind=='title':
            value=plain(value,120);span=title_span(text,Tags(text))
            if span:start,end,new=span[0],span[1],escape(value)
            else:start=end=head_end(text);new='<title>'+escape(value)+'</title>\n'
        elif kind=='description' and tag is None:
            start=end=head_end(text);new='<meta name="description" content="'+escape(value,quote=True)+'">\n'
        else:
            attribute={'description':'content','image_alt':'alt','broken_link':'href'}[kind]
            if kind=='broken_link':
                u=urlsplit(value)
                if u.scheme or u.netloc or '\\' in value:raise ValueError('Link repair must stay local')
                target=local_target(root,f['file'],value)
                if target is None or not target.is_file():raise ValueError('Link repair target does not exist')
            start=tag['start'];end=start+len(tag['raw'])
            if text[start:end]!=tag['raw']:raise ValueError('Source changed since audit')
            new=replace_attribute(tag['raw'],attribute,value)
        changes.setdefault(path,[]).append((start,end,new))
    # Validate every operation before writing any file. Reverse offsets preserve source positions.
    for ops in changes.values():
        last=-1
        for start,end,_ in sorted(ops):
            if start<last or end<start:raise ValueError('Overlapping edits')
            last=end
    for path,ops in changes.items():
        text=path.read_bytes().decode('utf-8')
        for start,end,new in sorted(ops,reverse=True):text=text[:start]+new+text[end:]
        write(path,text)
    return len(edits)
