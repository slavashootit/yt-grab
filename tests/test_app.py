"""Offline tests: python3 -m unittest discover -s tests

yt-dlp and gallery-dl are replaced by tiny scripts, and HOME points at a temporary folder, so the real queue,
settings and downloads are never touched.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

_home = tempfile.TemporaryDirectory(prefix="ytgrab-test-")
os.environ["HOME"] = _home.name
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
sys.dont_write_bytecode = True

import app  # noqa: E402
import photos  # noqa: E402
import sites  # noqa: E402

HOME = Path(_home.name)
IG = "https://www.instagram.com/someone/reels/"
DEAD = "[instagram][error] HTTP redirect to home page (https://www.instagram.com/)"


def tearDownModule():
    _home.cleanup()


def wait_for(check, seconds=8.0):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.05)
    return False


class Base(unittest.TestCase):
    def setUp(self):
        app.jobs.clear()
        app.IG_NO_COOKIES.clear()
        self.out = HOME / "out"
        app.save_settings({"out_dir": str(self.out), "cookies_browser": "", "auto_mp4": False})
        self.addCleanup(app.stop_all_jobs)

    def script(self, name, body):
        path = HOME / name
        path.write_text(f"#!{sys.executable}\nimport os, sys, time, subprocess\n{body}\n", "utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return str(path)

    def patch(self, target, name, value):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)


class Quality(Base):
    def test_limit_is_the_shorter_side(self):
        cmd = app.build_download_cmd("https://youtu.be/x", "1080", False, app.load_settings(), "log")
        self.assertEqual(cmd[cmd.index("--format-sort") + 1], "res:1080")
        self.assertNotIn("height<=", " ".join(cmd))

    def test_best_has_no_limit(self):
        self.assertNotIn("--format-sort", app.build_download_cmd("https://youtu.be/x", "best", False, app.load_settings(), "log"))

    def test_vertical_video_labels(self):
        info = {"formats": [{"height": 1920, "width": 1080, "vcodec": "avc1", "acodec": "none"},
                            {"height": 1280, "width": 720, "vcodec": "avc1", "acodec": "none"},
                            {"height": 1080, "width": 608, "vcodec": "avc1", "acodec": "none"}]}
        self.assertEqual([q["height"] for q in app.describe_video(info)["qualities"]], [1080, 720])

    def test_height_only_formats(self):
        info = {"formats": [{"height": 720, "vcodec": "avc1", "acodec": "mp4a"}]}
        self.assertEqual([q["height"] for q in app.describe_video(info)["qualities"]], [720])

    def test_profile_quality_is_valid_json_for_gallery_dl(self):
        value = photos.quality_args("720")[1].split("=", 1)
        self.assertEqual((value[0], json.loads(value[1])), ("downloader.ytdl.raw-options", {"format_sort": ["res:720"]}))
        self.assertEqual(photos.quality_args("best"), [])

    def test_batch_quality_reaches_every_link(self):
        self.patch(app, "run_job", lambda job: None)
        self.patch(app, "run_profile", lambda job: None)
        self.patch(photos, "gallery_bin", lambda own: "gallery-dl")
        res = app.start_batch(["https://youtu.be/a", IG, "https://youtu.be/a", "nonsense"], "720", True)
        self.assertEqual((len(res["added"]), res["duplicates"], len(res["errors"])), (2, 1, 1))
        video, profile = (app.jobs[a["id"]] for a in res["added"])
        self.assertEqual((video.quality, profile.info["quality"], profile.to_json()["video_quality"]), ("720", "720", "720"))
        again = app.Job.from_disk(json.loads(json.dumps(profile.to_disk())))
        self.assertEqual(again.info["quality"], "720")

    def test_batch_over_the_limit_is_reported(self):
        self.patch(app, "run_job", lambda job: None)
        res = app.start_batch([f"https://youtu.be/{n}" for n in range(app.BATCH_LIMIT + 3)], "best", False)
        self.assertEqual((len(res["added"]), len(res["errors"])), (app.BATCH_LIMIT, 3))


class Period(Base):
    def downloaded(self, days, date_from="2026-09-01"):
        """What gallery-dl's --post-filter lets through, evaluated the way gallery-dl does it."""
        import datetime

        class Stop(Exception):
            pass

        def abort():
            raise Stop
        code, scope, kept = compile(photos.since_filter(date_from), "<filter>", "eval"), {"datetime": datetime.datetime, "abort": abort}, []
        for seen, day in enumerate(days, 1):
            try:
                if eval(code, scope, {"date": datetime.datetime.fromisoformat(day)}):
                    kept.append(day)
            except Stop:
                return kept, seen
        return kept, len(days)

    def test_old_pinned_posts_do_not_end_the_scan(self):
        kept, seen = self.downloaded(["2025-12-11", "2025-11-05", "2026-12-22", "2026-12-20", "2026-08-01", "2026-07-01", "2026-06-01"])
        self.assertEqual((kept, seen), (["2026-12-22", "2026-12-20"], 6))

    def test_command_uses_the_filter_only_with_a_start_date(self):
        def cmd(date_from):
            return photos.profile_cmd("g", "u", "reels", HOME, HOME / "a", [], date_from)
        self.assertNotIn("--date-after", cmd("2026-09-01"))
        self.assertIn("--post-filter", cmd("2026-09-01"))
        self.assertIn("pinned=false", cmd(""))

    def test_a_period_is_not_cut_at_the_latest_hundred(self):
        def cmd(date_from):
            return photos.profile_cmd("g", "u", "reels", HOME, HOME / "a", [], date_from)
        self.assertIn(f"max-posts={photos.PERIOD_MAX_POSTS}", cmd("2026-09-01"))
        self.assertIn(f"max-posts={photos.PROFILE_MAX_POSTS}", cmd(""))

    def test_reels_saved_from_another_profile_are_counted(self):
        """gallery-dl prints "# path" for them, and that path does not exist in this profile's folder."""
        self.patch(photos, "gallery_bin", lambda own: self.script("gallery", 'print("# /nowhere/a.mp4\\n# /nowhere/b.mp4", flush=True); time.sleep(1)'))
        job = app.start_profile(IG, "reels", "2026-09-01", "", False)
        self.assertTrue(wait_for(lambda: job.current.startswith("уже скачано раніше: 2")), job.current)
        self.assertTrue(wait_for(lambda: job.status == "done"))
        self.assertEqual((job.note, job.error), ("Уже були завантажені раніше: 2", "Нових постів немає"))

    def test_reaching_the_limit_is_said_aloud(self):
        self.patch(photos, "PERIOD_MAX_POSTS", 5)
        files = [HOME / f"2026-12-0{n} - a [Abcdefg{n}].mp4" for n in range(1, 6)]
        for f in files:
            f.write_bytes(b"x")
        self.patch(photos, "gallery_bin", lambda own: self.script("gallery", f"print({chr(10).join(map(str, files))!r})"))
        job = app.start_profile(IG, "reels", "2026-09-01", "", False)
        self.assertTrue(wait_for(lambda: job.status == "done"), job.error)
        self.assertEqual(len(job.files), 5)
        self.assertIn("більше за раз не беру", job.error)


class Errors(Base):
    def test_expired_login(self):
        text = sites.friendly_error(DEAD, IG, "chrome")
        self.assertTrue(text.startswith("Вхід в Instagram у Chrome застарів"), text)
        self.assertIn("Повторити", text)
        self.assertNotIn("[instagram][error]", text)

    def test_no_browser_chosen(self):
        self.assertIn("Налаштування", sites.friendly_error(DEAD, IG, ""))

    def test_challenge_and_missing_profile(self):
        self.assertTrue(sites.friendly_error(DEAD.replace("home", "challenge"), IG, "chrome").startswith("Instagram просить підтвердити"))
        self.assertIn("не показав цей профіль",
                      sites.friendly_error("[instagram][error] NotFoundError: Requested user could not be found", IG, "chrome"))

    def test_gallery_error_line_wins_over_later_noise(self):
        self.assertEqual(app.last_error_line(DEAD + "\n[instagram][info] Use '-o cursor=…'"), DEAD)

    def test_profile_card_explains_the_expired_login(self):
        app.save_settings({"cookies_browser": "firefox"})
        self.patch(photos, "gallery_bin", lambda own: self.script("gallery", f"print({DEAD!r}); sys.exit(1)"))
        job = app.start_profile(IG, "reels", "", "", False)
        self.assertTrue(wait_for(lambda: job.status == "error"), job.status)
        self.assertTrue(job.error.startswith("Вхід в Instagram у Firefox застарів"), job.error)
        self.assertTrue(job.can_retry())

    def test_photo_post_is_read_without_a_dead_login(self):
        app.save_settings({"cookies_browser": "firefox"})
        body = f"""
if "--cookies-from-browser" in sys.argv:
    print({DEAD!r}, file=sys.stderr); sys.exit(1)
print('[[3, "https://x/1.jpg", {{"extension": "jpg", "username": "u"}}]]')"""
        self.patch(photos, "gallery_bin", lambda own: self.script("gallery", body))
        self.assertEqual(app.fetch_photos("https://www.instagram.com/p/abc/", app.load_settings())["images"], 1)


class Jobs(Base):
    def ytdlp(self, body):
        path = self.script("yt-dlp", body)
        self.patch(app, "ytdlp_bin", lambda: path)

    def test_network_hiccup_is_retried(self):
        mark = HOME / "tries"
        mark.unlink(missing_ok=True)
        self.ytdlp(f"""
n = len(open({str(mark)!r}).read()) if os.path.exists({str(mark)!r}) else 0
open({str(mark)!r}, "a").write("x")
if n < 1:
    print("ERROR: [x] Read timed out."); sys.exit(1)
open(sys.argv[sys.argv.index("--print-to-file") + 2], "a").write("/tmp/video.mkv\\n")""")
        timer = app.threading.Timer
        self.patch(app.threading, "Timer", lambda delay, *a, **k: timer(0.05, *a, **k))
        job = app.start_job("https://example.com/v", "", "best", False)
        self.assertTrue(wait_for(lambda: job.status == "done"), (job.status, job.error))
        self.assertEqual((job.attempts, len(mark.read_text())), (1, 2))

    def test_permanent_error_is_not_retried(self):
        self.ytdlp('print("ERROR: [x] Private video"); sys.exit(1)')
        job = app.start_job("https://example.com/v", "", "best", False)
        self.assertTrue(wait_for(lambda: job.status == "error"))
        self.assertEqual(job.attempts, 0)

    def test_cancel_stops_the_whole_process_group(self):
        pid = HOME / "child"
        pid.unlink(missing_ok=True)
        self.ytdlp(f"""
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
open({str(pid)!r}, "w").write(str(child.pid))
time.sleep(60)""")
        job = app.start_job("https://example.com/v", "", "best", False)
        self.assertTrue(wait_for(lambda: pid.exists() and pid.read_text()))
        child = int(pid.read_text())
        app.cancel_job(job.id)
        self.assertTrue(wait_for(lambda: job.status == "cancelled"), job.status)

        def gone():
            out = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], capture_output=True, text=True).stdout.strip()
            return not out or out.startswith("Z")
        self.assertTrue(wait_for(gone), "ffmpeg-like child is still running")

    def test_no_mp4_stops_conversions_and_keeps_the_files(self):
        self.patch(app, "run_convert", lambda job: None)
        self.patch(app.converter, "probe", lambda path: {"path": path, "duration": 1, "width": 1080, "height": 1920, "vcodec": "vp9",
                                                         "hdr": False, "acodec": "aac", "channels": 2, "transfer": None})
        parent = app.Job("https://example.com/v", "", "best", False)
        app.jobs[parent.id] = parent
        for n in range(3):
            path = HOME / f"{n}.webm"
            path.write_bytes(b"x")
            parent.files.append(str(path))
        parent.mp4 = True
        app.queue_mp4(parent, {})
        self.assertEqual(len(parent.children), 3)
        app.skip_mp4(parent.id)
        self.assertEqual({c.status for c in parent.children}, {"cancelled"})
        self.assertFalse(parent.mp4)
        self.assertTrue(all(Path(f).exists() for f in parent.files))

    def test_cancel_while_the_post_is_looked_up(self):
        mark = HOME / "started"
        job = app.Job("https://www.instagram.com/p/a/", "", "photos", False, kind="photos")
        job.cancelled = True
        code, _, _ = app.run_gallery(job, [self.script("gallery", f'open({str(mark)!r}, "w")')], {})
        self.assertEqual((code, mark.exists()), (1, False))


class Progress(Base):
    LINE = app.PROGRESS_PREFIX + " 50.0%|1MiB/s|00:10|{}|{}|https://i.ytimg.com/a.jpg|A | title"

    def test_batch_card_gets_its_name_and_preview(self):
        job = app.Job("https://youtu.be/a", "", "best", True)
        app.parse_progress(job, self.LINE.format("NA", "NA"))
        self.assertEqual((job.title, job.thumbnail, job.percent), ("A | title", "https://i.ytimg.com/a.jpg", 50.0))

    def test_a_channel_is_not_renamed_after_its_video(self):
        job = app.Job("https://youtube.com/@a/videos", "", "best", True)
        app.parse_progress(job, self.LINE.format("1", "4"))
        self.assertEqual((job.title, job.item), (job.url, "1/4"))


class Files(Base):
    def test_safari_access(self):
        self.assertFalse(app.cookies_readable("safari"))
        path = HOME / app.SAFARI_COOKIES[0]
        path.parent.mkdir(parents=True)
        path.write_bytes(b"cook")
        self.assertTrue(app.cookies_readable("safari"))

    def test_settings_are_private_and_leave_no_temporary_files(self):
        app.save_settings({"groq_api_key": "k"})
        self.assertEqual(app.SETTINGS_FILE.stat().st_mode & 0o777, 0o600)
        self.assertEqual([p.name for p in app.CONFIG_DIR.glob("*.tmp")], [])

    def test_outdated_gallery_dl_is_noticed_on_its_own(self):
        site = app.VENV_DIR / "lib/python3.12/site-packages"
        for name in ("yt_dlp-2026.12.12", "gallery_dl-1.32.22"):
            (site / f"{name}.dist-info").mkdir(parents=True, exist_ok=True)
        self.patch(app, "pypi_version", {"yt-dlp": "2026.12.12", "gallery-dl": "1.32.23"}.get)
        app.write_state(ytdlp_checked=time.time(), ytdlp_latest="2026.12.12")  # as left by YT Grab 1.5.5
        self.assertEqual(app.outdated_tools(), {"gallery-dl": "1.32.23"})


if __name__ == "__main__":
    unittest.main()
