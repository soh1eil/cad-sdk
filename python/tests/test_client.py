"""Offline tests against the mock in mock_server.py."""
import json
import threading

import pytest
from mock_server import TOKEN, start

from cadclient import CadError, Client, ops

BOX = (
    {"id": "base_sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": "w", "h": 40}]},
    {"id": "base", "type": "extrude", "sketch": "base_sk", "distance": 8},
)


@pytest.fixture
def mock():
    state, url, server = start()
    state.url = url
    yield state
    server.shutdown()
    server.server_close()


@pytest.fixture
def client(mock):
    return Client.from_mcp_url(f"{mock.url}/mcp/t/{TOKEN}")


def test_link_is_parsed_and_the_token_never_shown(mock, client):
    assert client.base_url == mock.url
    assert TOKEN not in repr(client)
    with pytest.raises(ValueError):
        Client.from_mcp_url(mock.url + "/mcp")
    with pytest.raises(CadError) as error:
        Client("cad_wrong", mock.url).list_projects()
    assert (error.value.status, error.value.code) == (401, "unauthorized")
    assert "cad_wrong" not in str(error.value)
    assert all(TOKEN not in path for _, path in mock.requests)


def test_projects(client):
    project = client.create_project("براکت")
    assert [p.id for p in client.list_projects()] == [project.id]
    assert client.rename_project(project.id, "new").name == "new"
    assert client.get_project(project.id).name == "new"
    with pytest.raises(CadError) as error:
        client.state("p_missing")
    assert error.value.code == "not_found"


def test_delete_is_left_to_the_person(mock, client):
    project = client.create_project("kept")
    mock.requests.clear()
    with pytest.raises(CadError) as error:
        client.delete_project(project.id)
    assert error.value.status == 403 and error.value.code == "delete_on_site" and "site" in error.value.hint
    assert not mock.requests and client.get_project(project.id).name == "kept"


def test_changes_undo_and_errors(client):
    pid = client.create_project("plate").id
    state = client.apply_changes(pid, [ops.set_parameters(w=80), ops.add_features(*BOX)])
    assert state.ok and state.version == 2 and state.doc["parameters"] == [{"name": "w", "value": 80}]
    changed = client.apply_changes(pid, [ops.update_feature("base", distance=10)], base_version=2)
    assert changed.doc["features"][1]["distance"] == 10
    with pytest.raises(CadError) as conflict:
        client.apply_changes(pid, [ops.delete_features("base")], base_version=2)
    assert conflict.value.code == "version_conflict"
    with pytest.raises(CadError) as unknown:
        client.apply_changes(pid, [ops.delete_features("ghost")])
    assert "base_sk" in unknown.value.hint
    assert client.undo(pid).doc["features"][1]["distance"] == 8
    assert client.redo(pid).doc["features"][1]["distance"] == 10
    assert client.wait_for_build(pid, 2).version >= 2
    failed = client.apply_changes(pid, [ops.add_features({"id": "r", "type": "fillet", "mock_error": "too large"})])
    assert not failed.ok and failed.errors == ["r: too large (fix it)"]


def test_operation_builders():
    assert ops.move_feature("a", None) == {"op": "move_feature", "id": "a", "after": None}
    assert ops.delete_parameters("w") == {"op": "delete_parameters", "names": ["w"]}
    assert ops.add_features({"type": "sketch"}, after="x")["after"] == "x"
    json.dumps([ops.set_parameters({"w": 1}, h="w/2")])


def test_render_options_are_sent_as_json(mock, client):
    pid = client.create_project("r").id
    png = client.render(pid, "top", face={"side": "+Z"}, zoom=3, section={"plane": "XZ"})
    assert png.startswith(b"\x89PNG")
    path = mock.requests[-1][1]
    assert "view=top" in path and "zoom=3" in path and "face=%7B%22side%22" in path


@pytest.mark.parametrize("long_report", [False, True])
def test_export_to_file_stays_in_the_folder(mock, client, tmp_path, long_report):
    mock.long_report = long_report
    pid = client.create_project("part").id
    result = client.export_to_file(pid, "step", tmp_path)
    assert result.path == tmp_path / "part.step" and result.path.read_bytes().startswith(b"ISO-10303-21")
    assert result.report["ok"] and result.version == 1


def test_rate_limit_is_retried(mock, client):
    mock.rate_limit_next = 2
    assert client.list_projects() == []
    assert len(mock.requests) == 3


def test_live_events(mock):
    websockets = pytest.importorskip("websockets.sync.server")

    def handler(socket):
        assert socket.request.headers["Authorization"] == f"Bearer {TOKEN}"
        socket.send(json.dumps({"type": "state", "version": 1}))
        socket.send(json.dumps({"type": "building", "version": 2}))

    with websockets.serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        with Client(TOKEN, f"http://127.0.0.1:{port}").events("p_1", timeout=10) as stream:
            assert [e["type"] for e in stream] == ["state", "building"]
        server.shutdown()


def test_running_is_not_a_failure(mock, client):
    pid = client.create_project("heavy").id
    mock.busy = 2
    state = client.apply_changes(pid, [ops.add_features(*BOX)])
    assert state.building and state.build.status == "running" and state.build.progress["total"] == 2
    done = client.wait_for_build(pid, state.version)
    assert not done.building and done.build.status == "done"


def test_202_is_asked_again(mock, client, tmp_path):
    pid = client.create_project("heavy").id
    mock.busy = 2
    before = len(mock.requests)
    assert client.render(pid).startswith(b"\x89PNG")
    assert len(mock.requests) - before == 3
    mock.busy = 1
    assert client.export_to_file(pid, "step", tmp_path).report["ok"]
    mock.busy = 1
    assert client.geometry(pid) == {"faces": [], "edges": []}


def test_build_timeout(mock):
    client = Client(TOKEN, mock.url, build_timeout=0.1)
    pid = client.create_project("stuck").id
    mock.busy = 1000
    with pytest.raises(TimeoutError):
        client.render(pid)
    with pytest.raises(TimeoutError):
        client.wait_for_build(pid)


def test_upload_and_import(mock, client, tmp_path):
    pid = client.create_project("imp").id
    (tmp_path / "a.step").write_bytes(b"ISO-10303-21;\n")
    file_id = client.upload_file(pid, tmp_path / "a.step")
    assert mock.uploads == [b"ISO-10303-21;\n"] and len(file_id) == 64
    result = client.import_file(pid, file_id, "rebuild")
    assert mock.imports == 2 and result.features[0]["type"] == "imported"
    assert [o["op"] for o in result.ops()] == ["add_features"]
    state = client.apply_changes(pid, [ops.set_document(result.document())])
    assert state.doc["features"][0]["id"] == "imp1"


def test_work_sessions(mock, client):
    pid = client.create_project("team").id
    with client.start_work(pid, worker="a", part="base") as session:
        assert session.add_features(*BOX).version == 2
        assert session.undo().doc["features"] == []
        with pytest.raises(CadError) as taken:
            client.start_work(pid, worker="b", part="base")
        assert taken.value.code == "part_taken"
    assert mock.sessions == {}
    with pytest.raises(CadError):
        session.add_features(*BOX)


def test_running_tools_are_called_again(mock, client):
    client.poll_interval = 0.01
    pid = client.create_project("tools").id
    for call, tool in (
        (lambda: client.find(pid, "calculation", query="key"), "find"),
        (lambda: client.add(pid, "part", items=[{"id": "x", "size": "M6"}]), "add"),
        (lambda: client.calculate(pid, "key_stress", {"torque": "1 N*m"}), "calculate"),
        (lambda: client.check_model(pid, assertions=["interference = 0"]), "check_model"),
        (lambda: client.make(pid, "drawing"), "make"),
    ):
        mock.running, mock.calls[:] = 2, []
        assert call() == {"ok": True, "tool": tool}
        assert len(mock.calls) == 3 and mock.calls[0] == mock.calls[2]  # the same arguments each time
        assert None not in mock.calls[0][1].values()
    mock.running = 1000
    with pytest.raises(TimeoutError):
        client.check_model(pid, timeout=0.05)


def test_server_restarting(mock, client):
    client.restart_wait = 0.01
    mock.restarting = 2
    project = client.create_project("restart")  # REST: not run, so repeated
    mock.restarting = 2
    assert client.find(project.id)["ok"]  # tool: not run, so repeated
    mock.cut_by_restart, mock.calls[:] = 1, []
    with pytest.raises(CadError) as refused:  # cut off half way: may have saved something
        client.add(project.id, items=[])
    assert refused.value.code == "server_restarting" and refused.value.hint and not mock.calls
    mock.restarting = 100
    with pytest.raises(CadError):
        client.find(project.id)
