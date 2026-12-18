from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from pathlib import PurePosixPath
from backend.modelos.enums import ModoDiccionario


def _validar_nombre_archivo_seguro(valor: str, extension: str) -> str:
    limpio = valor.strip()
    if not limpio or any(ord(c) < 32 for c in limpio):
        raise ValueError("Nombre de archivo inválido o con caracteres de control.")

    if "/" in limpio or "\\" in limpio or limpio in (".", "..") or ".." in limpio:
        raise ValueError(f"Ruta no permitida en '{valor}'. Solo se permite el nombre base del archivo.")

    if PurePosixPath(limpio).name != limpio:
        raise ValueError(f"Nombre de archivo no válido: '{valor}'.")

    if not limpio.lower().endswith(extension):
        raise ValueError(f"El archivo '{limpio}' debe terminar en '{extension}'.")

    return limpio

class DiccionarioCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=80)
    modo: ModoDiccionario = ModoDiccionario.CUSTOM

    # Modo custom: palabras separadas por salto de línea y/o nombres de archivo .txt ya validados
    palabras: List[str] = Field(default_factory=list, max_length=50000)
    archivos_txt: List[str] = Field(default_factory=list, max_length=20)

    # Modo web: URL y profundidad/recursión controlada
    url: Optional[str] = Field(default=None, max_length=2048)
    recursiones: int = Field(default=1, ge=0, le=4)

    # Regla opcional (.rule) asociada o subida junto al diccionario
    archivo_regla: Optional[str] = Field(default=None, max_length=120)

    @field_validator("nombre")
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio or any(ord(c) < 32 for c in limpio):
            raise ValueError("El nombre del diccionario no puede estar vacío ni con caracteres raros.")
        return limpio


    @field_validator("palabras")
    @classmethod
    def limpiar_palabras(cls, v: List[str]) -> List[str]:
        resultado: List[str] = []
        for linea in v:
            if not linea:
                continue
            limpia = linea.strip("\r\n")
            if not limpia.strip():
                continue
            if "\x00" in limpia or "\n" in limpia or "\r" in limpia:
                raise ValueError("Una entrada de diccionario contiene saltos de línea o bytes nulos.")
            resultado.append(limpia)
        return resultado

    
    @field_validator("archivos_txt")
    @classmethod
    def validar_txt(cls, v: List[str]) -> List[str]:
        return [_validar_nombre_archivo_seguro(nombre, ".txt") for nombre in v]


    @field_validator("archivo_regla")
    @classmethod
    def validar_regla_opcional(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        return _validar_nombre_archivo_seguro(v, ".rule")


    @field_validator("url")
    @classmethod
    def validar_esquema_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        limpia = v.strip()
        if not limpia or any(ord(c) < 32 for c in limpia):
            raise ValueError("La URL contiene caracteres inválidos.")
        if not (limpia.startswith("http://") or limpia.startswith("https://")):
            raise ValueError("La URL solo puede usar esquemas http:// o https://.")
        return limpia

    @model_validator(mode="after")
    def validar_coherencia_modo(self) -> "DiccionarioCreate":
        if self.modo == ModoDiccionario.CUSTOM:
            if not self.palabras and not self.archivos_txt:
                raise ValueError("En modo personalizado debes indicar palabras o subir al menos un archivo .txt.")
        elif self.modo == ModoDiccionario.WEB:
            if not self.url:
                raise ValueError("En modo web debes indicar una URL objetivo.")
        return self


class Diccionario(DiccionarioCreate):
    id: str = Field(..., min_length=1, max_length=64)
    ruta_relativa: str = Field(..., min_length=1, max_length=255)
    total_entradas: int = Field(default=0, ge=0)
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("ruta_relativa")
    @classmethod
    def validar_ruta_relativa(cls, v: str) -> str:
        limpia = v.strip()
        if not limpia or "\\" in limpia or limpia.startswith("/") or limpia.startswith("~") or any(ord(c) < 32 for c in limpia):
            raise ValueError("ruta_relativa inválida o insegura.")
        posix_path = PurePosixPath(limpia)
        if posix_path.is_absolute() or ".." in posix_path.parts or "." in posix_path.parts:
            raise ValueError("ruta_relativa contiene traversal o segmentos no permitidos.")
        return posix_path.as_posix()