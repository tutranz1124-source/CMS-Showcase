"""Small SQLite repository with atomic writes and schema initialization."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import json

from .models import slugify

V4_FIELDS = ("title", "location", "description", "status", "slug", "landingUrl", "seoTitle", "seoDescription", "coverImage", "coverAlt")
FIELDS = V4_FIELDS + ("propertyType", "developmentStage", "extendedDescription", "highlights", "gallery")
JSON_FIELDS = frozenset({"highlights", "gallery"})


def project_record(row):
    result = dict(row)
    for key in JSON_FIELDS:
        result[key] = json.loads(result[key])
    return result


def project_values(record):
    return tuple(json.dumps(record[key], ensure_ascii=False) if key in JSON_FIELDS else record[key] for key in FIELDS)

SEED = (
    ("p1", "The Canopy", "Garden District · Fictional", "A quiet residential collection built around open green spaces.", "published", "the-canopy", "./landing-demo.html", "", ""),
    ("p2", "Meridian House", "Riverside · Fictional", "Contemporary homes with a connection to the waterfront.", "published", "meridian-house", "", "", ""),
    ("p3", "Studio Quarter", "Arts District · Fictional", "A mixed-use concept for creative urban living.", "draft", "studio-quarter", "", "", ""),
)


# Only fresh databases receive the enriched fictional seed. Existing rows and
# older migration fixtures are never rewritten.
SEED_CONTENT = {
    "p1": {"propertyType":"Residential","developmentStage":"Concept","extendedDescription":"The Canopy is a fictional design study exploring a quieter relationship between home and landscape. Shared garden spaces and sheltered thresholds connect the imagined residences to the outdoors.\n\nThe collection studies how natural textures, generous daylight and simple circulation can support everyday routines. Images illustrate the design direction rather than a real development.","highlights":["Landscape-led residential concept","Sheltered outdoor gathering spaces","Natural textures and generous daylight"],"gallery":["hero","interior"]},
    "p2": {"propertyType":"Residential","developmentStage":"Concept","extendedDescription":"Meridian House imagines an urban waterfront address shaped by light, views and the rhythm of the surrounding landscape. The concept pairs a contemporary building silhouette with welcoming shared spaces.\n\nInterior studies emphasize flexible rooms, warm finishes and a gradual transition between private living and communal areas. This is an illustrative portfolio concept.","highlights":["Waterfront-inspired architectural concept","Flexible living arrangements","Warm, understated interior palette"],"gallery":["interior","studio"]},
    "p3": {"propertyType":"Mixed-use","developmentStage":"Concept","extendedDescription":"Studio Quarter is an unpublished fictional study of spaces for creative work and everyday living. Its concept explores adaptable rooms, textured facades and shared spaces for informal collaboration.","highlights":["Adaptable mixed-use concept","Creative workspace study","Textured architectural materials"],"gallery":["studio","interior"]},
}


@contextmanager
def connection(path: Path, write: bool = False):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with connection(path, write=True) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        fresh_database = version == 0
        if fresh_database:
            db.execute("""CREATE TABLE projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL, location TEXT NOT NULL, description TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('draft','published')),
                slug TEXT NOT NULL UNIQUE, landingUrl TEXT NOT NULL,
                seoTitle TEXT NOT NULL, seoDescription TEXT NOT NULL
            )""")
            db.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)", SEED)
            db.execute("PRAGMA user_version = 1")
            version = 1
        if version == 1:
            # Separate singleton documents for settings; never reseed existing projects.
            db.execute("""CREATE TABLE cms_settings (
                key TEXT PRIMARY KEY CHECK(key IN ('site','tracking')),
                value TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE leads (
                id TEXT PRIMARY KEY, createdAt INTEGER NOT NULL,
                projectId TEXT NOT NULL, projectTitle TEXT NOT NULL,
                topic TEXT NOT NULL, source TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('new','contacted','closed')),
                note TEXT NOT NULL, attribution TEXT NOT NULL
            )""")
            # Keep historical project snapshots even after project deletion.
            db.execute("PRAGMA user_version = 2")
            version = 2
        if version == 2:
            db.execute("ALTER TABLE projects ADD COLUMN coverImage TEXT NOT NULL DEFAULT 'auto' CHECK(coverImage IN ('auto','hero','canopy','meridian','studio','interior'))")
            db.execute("ALTER TABLE projects ADD COLUMN coverAlt TEXT NOT NULL DEFAULT ''")
            db.execute("PRAGMA user_version = 3")
            version = 3
        if version == 3:
            # Replace the v3 fixed-catalog constraint without changing records or order.
            db.execute("""CREATE TABLE projects_v4 (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, location TEXT NOT NULL,
                description TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('draft','published')),
                slug TEXT NOT NULL UNIQUE, landingUrl TEXT NOT NULL, seoTitle TEXT NOT NULL,
                seoDescription TEXT NOT NULL, coverImage TEXT NOT NULL DEFAULT 'auto',
                coverAlt TEXT NOT NULL DEFAULT ''
            )""")
            columns = "id, " + ", ".join(V4_FIELDS)
            db.execute(f"INSERT INTO projects_v4 ({columns}) SELECT {columns} FROM projects ORDER BY rowid")
            db.execute("DROP TABLE projects")
            db.execute("ALTER TABLE projects_v4 RENAME TO projects")
            db.execute("""CREATE TABLE media (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, width INTEGER NOT NULL,
                height INTEGER NOT NULL, data BLOB NOT NULL
            )""")
            db.execute("PRAGMA user_version = 4")
            version = 4
        if version == 4:
            for field in ("propertyType", "developmentStage", "extendedDescription"):
                db.execute(f"ALTER TABLE projects ADD COLUMN {field} TEXT NOT NULL DEFAULT ''")
            for field in ("highlights", "gallery"):
                db.execute(f"ALTER TABLE projects ADD COLUMN {field} TEXT NOT NULL DEFAULT '[]'")
            db.execute("PRAGMA user_version = 5")
            version = 5
        if version == 5:
            db.execute("""CREATE TABLE content_revisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                createdAt INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('project','site')),
                resourceId TEXT NOT NULL,
                operation TEXT NOT NULL CHECK(operation IN ('create','update','delete','import')),
                beforeJson TEXT,
                afterJson TEXT,
                CHECK(beforeJson IS NOT NULL OR afterJson IS NOT NULL)
            )""")
            db.execute("PRAGMA user_version = 6")
            version = 6
        if version == 6:
            # Expand the operation constraint without changing historical IDs.
            sequence = db.execute("SELECT seq FROM sqlite_sequence WHERE name='content_revisions'").fetchone()
            db.execute("""CREATE TABLE content_revisions_v7 (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                createdAt INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('project','site')),
                resourceId TEXT NOT NULL,
                operation TEXT NOT NULL CHECK(operation IN ('create','update','delete','import','restore')),
                beforeJson TEXT,
                afterJson TEXT,
                CHECK(beforeJson IS NOT NULL OR afterJson IS NOT NULL)
            )""")
            db.execute("INSERT INTO content_revisions_v7 SELECT * FROM content_revisions ORDER BY id")
            db.execute("DROP TABLE content_revisions")
            db.execute("ALTER TABLE content_revisions_v7 RENAME TO content_revisions")
            if sequence:
                db.execute("DELETE FROM sqlite_sequence WHERE name='content_revisions'")
                db.execute("INSERT INTO sqlite_sequence(name,seq) VALUES ('content_revisions',?)", (sequence[0],))
            db.execute("PRAGMA user_version = 7")
            version = 7
        if version != 7:
            raise RuntimeError("Unsupported database schema version")
        if fresh_database:
            for project_id, content in SEED_CONTENT.items():
                columns = tuple(content)
                values = [json.dumps(content[key], ensure_ascii=False) if key in JSON_FIELDS else content[key] for key in columns]
                db.execute("UPDATE projects SET " + ", ".join(key + " = ?" for key in columns) + " WHERE id = ?", (*values, project_id))


def available_slug(db, title: str) -> str:
    base = slugify(title)
    candidate = base
    index = 2
    while db.execute("SELECT 1 FROM projects WHERE slug = ?", (candidate,)).fetchone():
        suffix = f"-{index}"
        candidate = base[:80-len(suffix)].rstrip("-") + suffix
        index += 1
    return candidate
