"""Atomic project-local edits, SHA compare-and-swap, and reversible backups."""
from pathlib import Path
import json, os, shutil, tempfile, time
from .common import sha
from .audit import analyze_text, strict_json

class WorkspaceError(ValueError):pass

class Workspace:
    def __init__(self,root):
        self.root=Path(root).resolve();self.root.mkdir(parents=True,exist_ok=True)
        if not self.root.is_dir():raise WorkspaceError('Workspace non valide')
    def _safe(self,name):
        if not isinstance(name,str) or not name or Path(name).is_absolute() or '\\' in name:
            raise WorkspaceError('Chemin relatif POSIX requis')
        parts=Path(name).parts
        if '..' in parts or any(p.startswith('.jaice') for p in parts):raise WorkspaceError('Chemin protégé')
        target=self.root.joinpath(*parts)
        for parent in [target,*target.parents]:
            if parent==self.root.parent:break
            if parent.is_symlink():raise WorkspaceError('Liens symboliques interdits')
        try:target.resolve().relative_to(self.root)
        except ValueError:raise WorkspaceError('Chemin hors workspace')
        return target
    def read(self,name):
        f=self._safe(name)
        if not f.is_file():raise WorkspaceError('Fichier introuvable : '+name)
        if f.stat().st_size>3_000_000:raise WorkspaceError('Fichier trop volumineux pour lecture directe')
        return f.read_text(encoding='utf-8')
    def hash(self,name):return sha(self._safe(name).read_bytes())
    def list_files(self):
        files=[]
        for p in sorted(self.root.rglob('*')):
            if p.is_file() and not p.is_symlink() and not any(part.startswith('.jaice') for part in p.relative_to(self.root).parts) and p.stat().st_size<=3_000_000:
                files.append(p.relative_to(self.root).as_posix())
        return files
    def write(self,name,content,expected_sha=None):
        if not isinstance(content,str):raise WorkspaceError('Écriture texte uniquement')
        f=self._safe(name)
        if f.suffix.lower() not in ('.js','.cjs','.mjs','.json','.html','.htm','.css','.md','.markdown','.txt','.mdc'):
            raise WorkspaceError('Extension hors périmètre')
        if len(content.encode('utf-8'))>3_000_000:raise WorkspaceError('Fichier trop grand')
        report=analyze_text(name,content,root=self.root)
        hard=[x for x in report['findings'] if x['severity']=='blocking']
        if hard:raise WorkspaceError('Écriture refusée : '+hard[0]['rule']+' — '+hard[0]['message'])
        if f.exists():
            if expected_sha is None:raise WorkspaceError('expected_sha requis pour remplacer un fichier existant')
            original=f.read_bytes()
            if sha(original)!=expected_sha:raise WorkspaceError('Collision SHA-256 : fichier modifié entre-temps')
            self._backup(name,original)
        elif expected_sha is not None:raise WorkspaceError('Le fichier n’existe pas : ne pas fournir expected_sha')
        f.parent.mkdir(parents=True,exist_ok=True)
        fd,path=tempfile.mkstemp(prefix='.jaice_',dir=f.parent)
        try:
            with os.fdopen(fd,'wb') as stream:stream.write(content.encode('utf-8'));stream.flush();os.fsync(stream.fileno())
            os.replace(path,f)
        finally:
            if os.path.exists(path):os.unlink(path)
        return {'path':name,'sha256':sha(content),'bytes':len(content.encode('utf-8')),'changed':True}
    def write_binary(self,name,content,expected_sha=None):
        """Atomic CAS update for recognized image data, with binary rollback backup."""
        from .avatar import image_header
        if not isinstance(content,bytes):raise WorkspaceError('Octets image requis')
        f=self._safe(name)
        if f.suffix.lower() not in ('.png','.webp','.jpg','.jpeg'):
            raise WorkspaceError('Extension image attendue')
        meta=image_header(content)
        if f.exists():
            if expected_sha is None:raise WorkspaceError('expected_sha obligatoire pour écraser une image')
            original=f.read_bytes()
            if sha(original)!=expected_sha:raise WorkspaceError('Collision SHA-256 : avatar déjà modifié')
            self._backup(name,original)
        elif expected_sha is not None:raise WorkspaceError('Image inexistante : expected_sha non autorisé')
        f.parent.mkdir(parents=True,exist_ok=True)
        fd,path=tempfile.mkstemp(prefix='.jaice_',dir=f.parent)
        try:
            with os.fdopen(fd,'wb') as stream:
                stream.write(content);stream.flush();os.fsync(stream.fileno())
            os.replace(path,f)
        finally:
            if os.path.exists(path):os.unlink(path)
        return {'path':name,'sha256':sha(content),'bytes':len(content),'format':meta['format'],'changed':True}

    def _backup(self,name,content):
        base=self.root/'.jaice_history';base.mkdir(exist_ok=True)
        entry={'path':name,'sha256':sha(content),'saved_at':time.time(),'backup_id':str(time.time_ns())}
        (base/(entry['backup_id']+'.json')).write_text(json.dumps(entry),encoding='utf-8')
        (base/(entry['backup_id']+'.bak')).write_bytes(content)
    def rollback(self,name,expected_sha=None):
        f=self._safe(name);base=self.root/'.jaice_history'
        if not base.exists():raise WorkspaceError('Pas de sauvegardes')
        entries=[]
        for meta in base.glob('*.json'):
            try:x=json.loads(meta.read_text());
            except Exception:continue
            if x['path']==name:entries.append(x)
        if not entries:raise WorkspaceError('Pas de sauvegarde pour '+name)
        last=max(entries,key=lambda e:int(e['backup_id']));backup=(base/(last['backup_id']+'.bak')).read_bytes()
        if sha(backup)!=last['sha256']:raise WorkspaceError('Sauvegarde corrompue')
        oldhash=sha(f.read_bytes()) if f.exists() else None
        if oldhash and expected_sha is None:raise WorkspaceError('expected_sha requis avant rollback du fichier existant')
        if expected_sha is not None and expected_sha!=oldhash:raise WorkspaceError('Collision SHA-256 au rollback')
        if oldhash:self._backup(name,f.read_bytes())
        f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(backup)
        # The restored historical entry should not be the next rollback's newest entry.
        return {'restored':name,'sha256':sha(backup)}
