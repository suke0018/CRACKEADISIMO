from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ReglaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100)
    nombre_archivo: Optional[str] = Field(default=None, max_length=120)
    es_kaonashi: bool = False
    descripcion: Optional[str] = Field(default=None, max_length=300)

    @field_validator("nombre_archivo")
    @classmethod
    def validar_extension_rule(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if not v.lower().endswith(".rule"):
            raise ValueError("Solo se admiten archivos de reglas con extensión .rule.")
        return v


class Regla(ReglaCreate):
    id: str = Field(..., min_length=1, max_length=64)
    ruta_relativa: str = Field(..., min_length=1, max_length=255)
    creado_en: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))