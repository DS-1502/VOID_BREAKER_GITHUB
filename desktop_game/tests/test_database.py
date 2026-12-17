from game import database

def test_pilot_and_run_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    monkeypatch.setattr(database, "DATA", tmp_path)
    database.init_db()
    uid="AA BB CC DD"
    pilot=database.ensure_pilot(uid)
    assert pilot["uid"]==uid
    database.rename_pilot(uid,"StarPilot")
    database.grant_score_upgrades(uid,1000)
    updated=database.get_pilot(uid)
    assert updated["name"]=="StarPilot"
    assert updated["fire_up"]==2
    database.save_run(uid,"StarPilot",1250,18,2,180)
    rows=database.leaderboard()
    assert rows[0]["name"]=="StarPilot"
    assert rows[0]["best_score"]==1250
