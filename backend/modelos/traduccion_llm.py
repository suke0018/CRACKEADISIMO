from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
import re
from typing import List, Optional, Set

from backend.modelos.enums import MotorCracking, TipoComandoLLM


FLAGS_PROHIBIDOS: Set[str] = {
    "-o",
    "--outfile",
    "--outfile-format",
    "--outfile-autohex-disable",
    "--potfile-path",
    "--potfile-disable",
    "--session",
    "--restore",
    "--show",
    "--left",
    "--wordlist",
    "-w",
    "--rules-file",
    "-r",
    "-g",
    "--generate-rules",
    "--debug-file",
    "--debug-mode",
    "--logfile-path",
    "--pidfile-path",
    "--scrapefile-path",
    "--hash-list",
    "--format",
}

_FLAG_RE = re.compile(r"^--?[a-zA-Z0-9][a-zA-Z0-9-]{0,31}$")
_VALOR_RE = re.compile(r"^[A-Za-z0-9_?+@\-,.:=]{1,64}$")

def _es_ruta_o_peligroso(valor: str) -> bool:
    bajo = valor.lower()
    if (
        "/" in valor
        or "\\" in valor
        or "~" in valor
        or ".." in valor
        or any(ord(c) < 32 or ord(c) == 127 for c in valor)
        or any(ch in valor for ch in ";|&$`><\"'")
    ):
        return True
    if any(bajo.endswith(ext) for ext in (".ssh", ".pub", ".pem", ".key", ".rule", ".txt", ".sh", ".py", ".exe", ".bat")):
        return True
    return False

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
        validados: List[str] = []
        for arg in v:
            limpio = arg.strip()
            if not limpio:
                continue
            # Si viene como "--flag=valor", separar y validar el nombre del flag
            nombre_flag = limpio.split("=", 1)[0].lower() if limpio.startswith("-") else limpio.lower()
            if nombre_flag in FLAGS_PROHIBIDOS:
                raise ValueError(f"Flag prohibido por seguridad en salida del LLM: '{limpio}'.")

            if _es_ruta_o_peligroso(limpio):
                raise ValueError(f"Argumento potencialmente peligroso o con ruta bloqueado: '{limpio}'.")

            if limpio.startswith("-"):
                if not _FLAG_RE.match(nombre_flag):
                    raise ValueError(f"Formato de flag no permitido: '{limpio}'.")
                if "=" in limpio:
                    _, val = limpio.split("=", 1)
                    if not val or not _VALOR_RE.match(val):
                        raise ValueError(f"Valor de flag no permitido: '{limpio}'.")
            else:
                if not _VALOR_RE.match(limpio):
                    raise ValueError(f"Valor de argumento no permitido: '{limpio}'.")

            validados.append(limpio)
        return validados

    @field_validator("mascara", "charset")
    @classmethod
    def validar_mascara_o_charset(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        limpio = v.strip()
        if not limpio:
            return None
        if _es_ruta_o_peligroso(limpio) or not _VALOR_RE.match(limpio):
            raise ValueError(f"Máscara o charset inválido/inseguro: '{limpio}'.")
        return limpio