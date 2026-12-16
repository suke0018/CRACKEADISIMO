from enum import Enum


class ModoEntrada(str, Enum):
    HASH = "hash"
    ZIP = "zip"
    DOCX = "docx"


class MotorCracking(str, Enum):
    HASHCAT = "hashcat"
    JOHN = "john"


class EstadoJob(str, Enum):
    PENDIENTE = "pendiente"
    TRADUCIENDO = "traduciendo"
    EJECUTANDO = "ejecutando"
    COMPLETADO = "completado"
    ERROR = "error"
    CANCELADO = "cancelado"


class ModoDiccionario(str, Enum):
    CUSTOM = "custom"
    WEB = "web"


class TipoComandoLLM(str, Enum):
    HASHCAT_ARGS = "hashcat_args"
    JOHN_ARGS = "john_args"
    SIN_ACCION = "sin_accion"