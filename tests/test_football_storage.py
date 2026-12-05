"""A transient file lock must not turn a completed inference into a lost decision."""

from pathlib import Path

from cthulhu import storage


def test_retry_one_windows_sharing_violation_preserves_json(tmp_path, monkeypatch):
    target = tmp_path / "session.json"
    storage.save(target, {"version": 1})
    replace = Path.replace
    attempts = []

    def temporarily_locked(self, destination):
        attempts.append(destination)
        if len(attempts) == 1:
            err = PermissionError("Transient sharing violation")
            err.winerror = 32
            raise err
        return replace(self, destination)

    monkeypatch.setattr(Path, "replace", temporarily_locked)
    monkeypatch.setattr(storage.time, "sleep", lambda n: None)
    storage.save(target, {"version": 2})
    assert len(attempts) == 2 and storage.read(target) == {"version": 2}
    assert not list(tmp_path.glob("*.tmp"))
