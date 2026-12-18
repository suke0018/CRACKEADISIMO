from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from pathlib import PurePosixPath

def _validar_nombre_archivo_seguro(valor: str, extension: str) -> str:
    limpio = valor.strip()
    if not limpio or any(ord(c) < 32 for c in limpio):
        raise ValueError("Nombre de archivo inválido o con caracteres de control.")

    # Rechazar cualquier separador de ruta (POSIX o Windows) y referencias de directorio
    if "/" in limpio or "\\" in limpio or limpio in (".", "..") or ".." in limpio:
        raise ValueError(f"Ruta no permitida en nombre de archivo: '{valor}'. Solo se permite el nombre base.")

    if PurePosixPath(limpio).name != limpio:
        raise ValueError(f"Nombre de archivo no válido: '{valor}'.")

    if not limpio.lower().endswith(extension):
        raise ValueError(f"El archivo debe tener extensión '{extension}'.")

    return limpio

def _validar_ruta_relativa_segura(ruta: str) -> str:
    limpia = ruta.strip()
    if not limpia or any(ord(c) < 32 for c in limpia):
        raise ValueError("La ruta relativa no puede estar vacía ni contener caracteres de control.")

    if "\\" in limpia:
        raise ValueError("Usa separadores '/' en ruta_relativa y evita rutas de Windows.")

    if limpia.startswith("/") or limpia.startswith("~"):
        raise ValueError("ruta_relativa no puede ser absoluta ni usar '~'.")

    posix_path = PurePosixPath(limpia)
    if posix_path.is_absolute() or ".." in posix_path.parts or "." in posix_path.parts:
        raise ValueError(f"Ruta relativa insegura o con traversal: '{ruta}'.")

    return posix_path.as_posix()

class ReglaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    nombre_archivo: Optional[str] = Field(default=None, max_length=120)
    es_kaonashi: bool = False
    descripcion: Optional[str] = Field(default=None, max_length=300)

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("El nombre de la regla no puede estar vacío ni contener caracteres de control.")
        return limpio

    @field_validator("nombre_archivo")
    @classmethod
    def validar_extension_rule(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        return _validar_nombre_archivo_seguro(v, ".rule")


class Regla(ReglaCreate):
    id: str = Field(..., min_length=1, max_length=64)
    ruta_relativa: str = Field(..., min_length=1, max_length=255)
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("id")
    @classmethod
    def validar_id(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or "/" in limpio or "\\" in limpio or ".." in limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("ID de regla inválido.")
        return limpio

    @field_validator("ruta_relativa")
    @classmethod
    def validar_ruta_relativa(cls, v: str) -> str:
        return _validar_ruta_relativa_segura(v)