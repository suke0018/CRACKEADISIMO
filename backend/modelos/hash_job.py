from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from backend.modelos.enums import EstadoJob, ModoEntrada, MotorCracking
from backend.modelos.traduccion_llm import TraduccionLLM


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
        if not v.lower().endswith(".rule"):
            raise ValueError("La regla personalizada debe terminar en .rule.")
        return v


class HashJobCreate(BaseModel):
    modo: ModoEntrada = ModoEntrada.HASH

    # Campo libre para que el usuario introduzca el tipo/código de hash (ej. "0", "1000", "zip", "sha256", etc.)
    tipo_hash: str = Field(..., min_length=1, max_length=64)

    # Requerido cuando modo == HASH; cuando es ZIP o DOCX puede venir ya extraído desde /archivo o extraerse en backend
    hash_objetivo: Optional[str] = Field(default=None, max_length=4096)

    # Identificador o nombre seguro del archivo ZIP/DOCX subido (si aplica)
    archivo_subido: Optional[str] = Field(default=None, max_length=255)

    # Diccionario seleccionado (nombre/ID seguro en datos/diccionarios o estándar)
    diccionario: str = Field(..., min_length=1, max_length=160)

    # Descripción en lenguaje natural de la contraseña/hash (ej: "tiene 2 números, empieza en mayúscula")
    descripcion_hash: Optional[str] = Field(default=None, max_length=400)

    # Checkboxes predefinidos
    opciones: OpcionesPredefinidas = Field(default_factory=OpcionesPredefinidas)

    # Instrucciones libres en lenguaje natural para traducir con el LLM
    instrucciones_nl: Optional[str] = Field(default=None, max_length=600)

    @field_validator("tipo_hash", "diccionario")
    @classmethod
    def no_vacio_sin_control(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("Campo inválido o con caracteres de control.")
        return limpio

    @field_validator("hash_objetivo")
    @classmethod
    def validar_hash_objetivo(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        limpio = v.strip()
        if not limpio or any(c in limpio for c in "\r\n\x00"):
            raise ValueError("El hash objetivo contiene caracteres inválidos.")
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