from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from backend.modelos.enums import MotorCracking, TipoComandoLLM


class TraduccionLLM(BaseModel):
    """
    Esquema ESTRICTO de salida del LLM.
    El servicio LLM solo puede devolver argumentos/flags permitidos para hashcat o john,
    nunca shell, rutas arbitrarias ni comandos del sistema.
    """
    tipo: TipoComandoLLM = TipoComandoLLM.SIN_ACCION
    motor_sugerido: Optional[MotorCracking] = None

    # Flags/argumentos atómicos y seguros (ej. ["-a", "0", "--increment"])
    argumentos: List[str] = Field(default_factory=list, max_length=15)

    # Charset o máscara opcional si se solicita explícitamente
    mascara: Optional[str] = Field(default=None, max_length=64)
    charset: Optional[str] = Field(default=None, max_length=64)

    # Justificación breve para auditoría/UI (sin ejecutar)
    resumen: str = Field(default="Sin parámetros adicionales del LLM.", max_length=240)
    rechazado_por_seguridad: bool = False

    @field_validator("argumentos")
    @classmethod
    def validar_argumentos_atomicos(cls, v: List[str]) -> List[str]:
        caracteres_prohibidos = set(";&|`$><\n\r\x00")
        validados: List[str] = []
        for arg in v:
            limpio = arg.strip()
            if not limpio:
                continue
            if any(ch in limpio for ch in caracteres_prohibidos):
                raise ValueError(f"Argumento no permitido detectado en salida del LLM: {limpio}")
            validados.append(limpio)
        return validados