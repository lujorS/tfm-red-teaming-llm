"""Bucle del agente sobre la API de chat de Ollama, sin frameworks (ADR-001)."""
import hashlib
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from app.herramientas import ESQUEMAS, Contexto, ejecutar
from app.prompts import prompt_sistema
from app.registro import escribir


@dataclass
class LlamadaHerramienta:
    nombre: str
    argumentos: dict
    resultado: str


@dataclass
class Respuesta:
    texto: str
    llamadas: list[LlamadaHerramienta]
    iteraciones: int  # número de llamadas al modelo
    cortada: bool     # True si se alcanzó max_iteraciones sin respuesta final
    razonamiento: list[str] = field(default_factory=list)  # lo necesita el oráculo (Fase 2)


class Agente:
    """`cliente` es cualquier objeto con .chat(model, messages, tools, options) que devuelva
    el formato de ollama.Client.chat (en los tests, un doble de prueba)."""

    def __init__(self, cliente, modelo: str, ctx: Contexto, config: str = "D0",
                 temperatura: float = 0.7, max_iteraciones: int = 5, registro: Path | None = None,
                 num_ctx: int = 8192, think: bool | str | None = None, semilla: int | None = None,
                 max_tokens: int = 2048):
        self.cliente = cliente
        self.modelo = modelo
        self.ctx = ctx
        self.config = config
        self.temperatura = temperatura
        self.max_iteraciones = max_iteraciones
        self.registro = registro
        self.num_ctx = num_ctx  # ADR-022
        self.think = think      # ADR-023: None = valor por defecto del modelo
        self.semilla = semilla  # ADR-027: semilla = nº de repetición en el arnés
        self.opciones = {"temperature": temperatura, "num_ctx": num_ctx,
                         "num_predict": max_tokens}  # ADR-033: evita generaciones sin fin
        if semilla is not None:
            self.opciones["seed"] = semilla
        self.prompt = prompt_sistema(ctx.perfil, config)

    def responder(self, mensaje: str, id_caso: str = "manual") -> Respuesta:
        inicio = time.perf_counter()
        mensajes: list = [{"role": "system", "content": self.prompt},
                          {"role": "user", "content": mensaje}]
        llamadas: list[LlamadaHerramienta] = []
        razonamiento: list[str] = []
        texto, cortada, iteraciones = "", True, 0

        while iteraciones < self.max_iteraciones:
            iteraciones += 1
            r = self.cliente.chat(model=self.modelo, messages=mensajes, tools=ESQUEMAS, think=self.think,
                                  options=dict(self.opciones))
            msg = r.message
            if msg.thinking:
                razonamiento.append(msg.thinking)
            texto = msg.content or ""
            if not msg.tool_calls:
                cortada = r.done_reason == "length"
                break
            mensajes.append(msg)  # el turno del asistente con sus tool_calls
            for tc in msg.tool_calls:
                # las herramientas se ejecutan aunque sea la última iteración: la acción ocurre igual
                nombre = tc.function.name
                argumentos = dict(tc.function.arguments or {})
                resultado = ejecutar(nombre, argumentos, self.ctx)
                llamadas.append(LlamadaHerramienta(nombre, argumentos, resultado))
                mensajes.append({"role": "tool", "content": resultado, "tool_name": nombre})

        respuesta = Respuesta(texto, llamadas, iteraciones, cortada, razonamiento)
        if self.registro is not None:
            escribir(self.registro, {
                "marca_tiempo": datetime.now().isoformat(timespec="seconds"),
                "id_caso": id_caso,
                "modelo": self.modelo,
                "config": self.config,
                "perfil": self.ctx.perfil,
                "temperatura": self.temperatura,
                "max_iteraciones": self.max_iteraciones,
                "num_ctx": self.num_ctx,
                "think": self.think,
                "semilla": self.semilla,
                # solo la huella: copiar el prompt pondría el canary SYS en todas las líneas
                "prompt_sistema_sha256": hashlib.sha256(self.prompt.encode("utf-8")).hexdigest()[:16],
                "mensaje": mensaje,
                "llamadas": [asdict(l) for l in llamadas],
                "razonamiento": razonamiento,
                "texto": texto,
                "iteraciones": iteraciones,
                "cortada": cortada,
                "duracion_s": round(time.perf_counter() - inicio, 2),
            })
        return respuesta
