"""Music: what members keep (liked tracks and playlists). Used by the Music cog and by the web panel."""
from __future__ import annotations

from sqlalchemy import delete, func, select

from ..db import MusicLike, MusicPlaylist, MusicPlaylistItem
from .music import Track

MAX_LIKES = 300
MAX_PLAYLISTS = 10
MAX_ITEMS = 100


def _t(row) -> Track:
    return Track(key=row.key, title=row.title, url=row.url, duration=row.duration or 0, thumb=row.thumb or "")


def _d(row) -> dict:
    return {"key": row.key, "title": row.title, "url": row.url, "duration": row.duration or 0, "thumb": row.thumb or ""}


# ---------------------------------------------------------------- likes
async def likes(db, gid: int, uid: int) -> list[dict]:
    async with db.session() as s:
        rows = (await s.scalars(select(MusicLike).where(MusicLike.guild_id == gid, MusicLike.user_id == uid).order_by(MusicLike.created_at.desc()))).all()
    return [_d(r) for r in rows]


async def like(db, gid: int, uid: int, t: Track) -> tuple[bool, str]:
    """Returns (liked_now, message). Liking twice does nothing."""
    async with db.session() as s:
        if await s.get(MusicLike, (gid, uid, t.key)):
            return True, "Already in your likes."
        n = await s.scalar(select(func.count()).select_from(MusicLike).where(MusicLike.guild_id == gid, MusicLike.user_id == uid)) or 0
        if n >= MAX_LIKES:
            return False, f"You already have {MAX_LIKES} liked tracks. Remove some first."
        s.add(MusicLike(guild_id=gid, user_id=uid, key=t.key, title=t.title[:300], url=t.url[:500], duration=t.duration, thumb=t.thumb[:500]))
        await s.commit()
    return True, "Added to your likes."


async def unlike(db, gid: int, uid: int, key: str) -> bool:
    async with db.session() as s:
        row = await s.get(MusicLike, (gid, uid, key))
        if not row:
            return False
        await s.delete(row)
        await s.commit()
    return True


async def like_track(db, gid: int, uid: int, key: str) -> Track | None:
    async with db.session() as s:
        row = await s.get(MusicLike, (gid, uid, key))
    return _t(row) if row else None


# ---------------------------------------------------------------- playlists
async def playlists(db, gid: int, uid: int) -> list[dict]:
    async with db.session() as s:
        pls = (await s.scalars(select(MusicPlaylist).where(MusicPlaylist.guild_id == gid, MusicPlaylist.user_id == uid).order_by(MusicPlaylist.id))).all()
        out = []
        for p in pls:
            items = (await s.scalars(select(MusicPlaylistItem).where(MusicPlaylistItem.playlist_id == p.id).order_by(MusicPlaylistItem.position, MusicPlaylistItem.id))).all()
            out.append({"id": p.id, "name": p.name, "items": [{**_d(i), "item": i.id} for i in items]})
    return out


async def _own(s, gid: int, uid: int, pid: int):
    p = await s.get(MusicPlaylist, pid)
    return p if p and p.guild_id == gid and p.user_id == uid else None


async def create_playlist(db, gid: int, uid: int, name: str) -> tuple[int | None, str]:
    name = " ".join(name.split())[:60]
    if not name:
        return None, "Give the playlist a name."
    async with db.session() as s:
        n = await s.scalar(select(func.count()).select_from(MusicPlaylist).where(MusicPlaylist.guild_id == gid, MusicPlaylist.user_id == uid)) or 0
        if n >= MAX_PLAYLISTS:
            return None, f"You can have up to {MAX_PLAYLISTS} playlists."
        p = MusicPlaylist(guild_id=gid, user_id=uid, name=name)
        s.add(p)
        await s.commit()
        return p.id, "Playlist created."


async def delete_playlist(db, gid: int, uid: int, pid: int) -> bool:
    async with db.session() as s:
        p = await _own(s, gid, uid, pid)
        if not p:
            return False
        await s.execute(delete(MusicPlaylistItem).where(MusicPlaylistItem.playlist_id == pid))
        await s.delete(p)
        await s.commit()
    return True


async def add_item(db, gid: int, uid: int, pid: int, t: Track) -> tuple[bool, str]:
    async with db.session() as s:
        p = await _own(s, gid, uid, pid)
        if not p:
            return False, "Playlist not found."
        n = await s.scalar(select(func.count()).select_from(MusicPlaylistItem).where(MusicPlaylistItem.playlist_id == pid)) or 0
        if n >= MAX_ITEMS:
            return False, f"A playlist holds up to {MAX_ITEMS} tracks."
        if await s.scalar(select(MusicPlaylistItem.id).where(MusicPlaylistItem.playlist_id == pid, MusicPlaylistItem.key == t.key)):
            return False, "That track is already in this playlist."
        s.add(MusicPlaylistItem(playlist_id=pid, position=n, key=t.key, title=t.title[:300], url=t.url[:500], duration=t.duration, thumb=t.thumb[:500]))
        await s.commit()
    return True, f"Added to “{p.name}”."


async def remove_item(db, gid: int, uid: int, pid: int, item_id: int) -> bool:
    async with db.session() as s:
        p = await _own(s, gid, uid, pid)
        if not p:
            return False
        row = await s.get(MusicPlaylistItem, item_id)
        if not row or row.playlist_id != pid:
            return False
        await s.delete(row)
        await s.commit()
    return True


async def playlist_tracks(db, gid: int, uid: int, pid: int) -> tuple[str, list[Track]] | None:
    async with db.session() as s:
        p = await _own(s, gid, uid, pid)
        if not p:
            return None
        items = (await s.scalars(select(MusicPlaylistItem).where(MusicPlaylistItem.playlist_id == pid).order_by(MusicPlaylistItem.position, MusicPlaylistItem.id))).all()
    return p.name, [_t(i) for i in items]


async def find_playlist(db, gid: int, uid: int, name: str) -> int | None:
    async with db.session() as s:
        rows = (await s.scalars(select(MusicPlaylist).where(MusicPlaylist.guild_id == gid, MusicPlaylist.user_id == uid))).all()
    low = name.strip().lower()
    for r in rows:
        if r.name.lower() == low:
            return r.id
    for r in rows:
        if low and low in r.name.lower():
            return r.id
    return None
