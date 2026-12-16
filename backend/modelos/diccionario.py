from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator

from backend.modelos.enums import ModoDiccionario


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
        if not limpio:
            raise ValueError("El nombre del diccionario no puede estar vacío.")
        return limpio

    @field_validator("palabras")
    @classmethod
    def limpiar_palabras(cls, v: List[str]) -> List[str]:
        return [linea.strip() for linea in v if linea and linea.strip()]

    @field_validator("archivos_txt")
    @classmethod
    def validar_txt(cls, v: List[str]) -> List[str]:
        for nombre in v:
            if not nombre.lower().endswith(".txt"):
                raise ValueError(f"Archivo no permitido para diccionario: {nombre} (se requiere .txt).")
        return v

    @field_validator("archivo_regla")
    @classmethod
    def validar_regla_opcional(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if not v.lower().endswith(".rule"):
            raise ValueError("El archivo de reglas debe terminar en .rule.")
        return v

    @field_validator("url")
    @classmethod
    def validar_esquema_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        limpia = v.strip()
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