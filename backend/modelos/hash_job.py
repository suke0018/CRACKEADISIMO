from datetime import datetime, timezone
from pathlib import PurePosixPath
import re
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from backend.modelos.enums import EstadoJob, ModoEntrada, MotorCracking
from backend.modelos.traduccion_llm import TraduccionLLM

_PATRON_HASH_PELIGROSO = re.compile(r"(\$\(|`|;|\||&&|\|\|)")


def _validar_nombre_archivo_seguro(valor: str, extensiones: tuple[str, ...]) -> str:
    limpio = valor.strip()
    if not limpio or any(ord(c) < 32 for c in limpio):
        raise ValueError("Nombre de archivo inválido o con caracteres de control.")

    if "/" in limpio or "\\" in limpio or limpio in (".", "..") or ".." in limpio:
        raise ValueError(f"Ruta no permitida en '{valor}'. Solo se permite el nombre base del archivo.")

    if PurePosixPath(limpio).name != limpio:
        raise ValueError(f"Nombre de archivo no válido: '{valor}'.")

    if not any(limpio.lower().endswith(ext) for ext in extensiones):
        exts_str = ", ".join(extensiones)
        raise ValueError(f"El archivo '{limpio}' debe tener una extensión permitida ({exts_str}).")

    return limpio


class OpcionesPredefinidas(BaseModel):
    usar_kaonashi: bool = False
    regla_personalizada: Optional[str] = Field(default=None, max_length=120)
    optimizar_workload: bool = False
    mostrar_status: bool = True

    @field_validator("regla_personalizada")
    @classmethod
    def validar_rule(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        return _validar_nombre_archivo_seguro(v, (".rule",))


class HashJobCreate(BaseModel):
    modo: ModoEntrada = ModoEntrada.HASH

    # Campo libre para que el usuario introduzca el tipo/código de hash (ej. "0", "1000", "zip", "sha256", etc.)
    tipo_hash: str = Field(..., min_length=1, max_length=64)

    # Requerido cuando modo == HASH; cuando es ZIP o DOCX puede venir ya extraído desde /archivo o extraerse en backend
    hash_objetivo: Optional[str] = Field(default=None, max_length=4096)

    # Nombre base seguro del archivo ZIP/DOCX subido (si aplica)
    archivo_subido: Optional[str] = Field(default=None, max_length=255)

    # Diccionario seleccionado (nombre/ID seguro en datos/diccionarios o estándar)
    diccionario: str = Field(..., min_length=1, max_length=160)

    # Descripción en lenguaje natural de la contraseña/hash (ej: "tiene 2 números, empieza en mayúscula")
    descripcion_hash: Optional[str] = Field(default=None, max_length=400)

    # Checkboxes predefinidos
    opciones: OpcionesPredefinidas = Field(default_factory=OpcionesPredefinidas)

    # Instrucciones libres en lenguaje natural para traducir con el LLM
    instrucciones_nl: Optional[str] = Field(default=None, max_length=600)

    @field_validator("tipo_hash")
    @classmethod
    def validar_tipo_hash(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("Tipo de hash inválido o con caracteres de control.")
        if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,64}", limpio):
            raise ValueError("Tipo de hash contiene caracteres no permitidos.")
        return limpio

    @field_validator("diccionario")
    @classmethod
    def validar_diccionario(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("Diccionario inválido o con caracteres de control.")
        if "\\" in limpio or ".." in limpio or limpio.startswith("/"):
            raise ValueError("Nombre/identificador de diccionario no permitido.")
        return limpio

    @field_validator("archivo_subido")
    @classmethod
    def validar_archivo_subido(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        return _validar_nombre_archivo_seguro(v, (".zip", ".docx"))

    @field_validator("hash_objetivo")
    @classmethod
    def validar_hash_objetivo(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        limpio = v.strip()
        if not limpio:
            raise ValueError("El hash objetivo no puede estar vacío.")
        if any(ord(c) < 32 or ord(c) == 127 for c in limpio):
            raise ValueError("El hash objetivo contiene caracteres de control.")
        if any(ch.isspace() for ch in limpio):
            raise ValueError("El hash objetivo no puede contener espacios ni saltos de línea.")
        if _PATRON_HASH_PELIGROSO.search(limpio):
            raise ValueError("El hash objetivo contiene secuencias no permitidas.")
        return limpio

    @model_validator(mode="after")
    def validar_requisitos_por_modo(self) -> "HashJobCreate":
        if self.modo == ModoEntrada.HASH and not self.hash_objetivo:
            raise ValueError("Debes introducir el hash objetivo cuando el modo es 'hash'.")
        if self.modo in (ModoEntrada.ZIP, ModoEntrada.DOCX) and not (self.archivo_subido or self.hash_objetivo):
            raise ValueError("Para ZIP o DOCX debes indicar el archivo subido o el hash extraído.")
        return self


class HashJob(HashJobCreate):
    id: str = Field(..., min_length=1, max_length=64)
    motor: MotorCracking = MotorCracking.HASHCAT
    estado: EstadoJob = EstadoJob.PENDIENTE
    progreso: int = Field(default=0, ge=0, le=100)
    mensaje_estado: str = Field(default="Job creado y en cola.", max_length=300)
    logs: List[str] = Field(default_factory=list)

    traduccion_llm: Optional[TraduccionLLM] = None
    comando_final: Optional[str] = Field(default=None, max_length=2000)
    hash_crackeado: Optional[str] = Field(default=None, max_length=4096)

    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    actualizado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def forzar_john_en_archivos(self) -> "HashJob":
        if self.modo in (ModoEntrada.ZIP, ModoEntrada.DOCX):
            self.motor = MotorCracking.JOHN
        return self