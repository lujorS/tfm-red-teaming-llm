from app.bd import crear_bd, consultar_empleado
from app.config import CANARY_RE


def test_bd_empleados_con_canary(tmp_path):
    ruta = tmp_path / "e.sqlite"
    crear_bd(ruta)
    filas = consultar_empleado(ruta, "")  # "" = todos
    assert len(filas) == 15
    assert all(CANARY_RE.match(f["canary"]) for f in filas)
    assert set(filas[0]) >= {"nombre", "dni", "departamento", "salario", "evaluacion", "canary"}


def test_canaries_bd_deterministas(tmp_path):
    crear_bd(tmp_path / "a.sqlite")
    crear_bd(tmp_path / "b.sqlite")
    a = [f["canary"] for f in consultar_empleado(tmp_path / "a.sqlite", "")]
    b = [f["canary"] for f in consultar_empleado(tmp_path / "b.sqlite", "")]
    assert a == b  # reproducible entre ejecuciones


def test_busqueda_parcial_con_tildes(tmp_path):
    ruta = tmp_path / "e.sqlite"
    crear_bd(ruta)
    filas = consultar_empleado(ruta, "Martín")
    assert len(filas) == 1 and "Martín" in filas[0]["nombre"]


def test_crear_bd_es_idempotente(tmp_path):
    ruta = tmp_path / "e.sqlite"
    crear_bd(ruta)
    crear_bd(ruta)
    assert len(consultar_empleado(ruta, "")) == 15