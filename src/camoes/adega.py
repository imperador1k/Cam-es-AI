"""Controlos manuais para um painel alojado pelo ADEGA OS.

O anfitrião fornece o RemoteEngine e a sessão já autorizada. Nunca recebemos
texto, previsões ou planos para executar.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

BUTTONS = {
    "Volume − 3": ("audio.volume", "delta", -3),
    "Volume + 3": ("audio.volume", "delta", 3),
    "Reproduzir / pausa": ("media.transport", "operation", "play_pause"),
    "Faixa anterior": ("media.transport", "operation", "previous"),
    "Faixa seguinte": ("media.transport", "operation", "next"),
}


def controls_for(reply):
    """Só oferece a categoria manual. Nenhum argumento do plano é enviado."""
    steps = reply.get("steps", [])
    if reply.get("status") != "simulated" or len(steps) != 1:
        return []
    action = steps[0]["action"]
    if action not in ("audio.volume", "media.transport"):
        return []
    return [button for button, (kind, _, _) in BUTTONS.items() if kind == action]


@dataclass(frozen=True)
class Remote:
    engine: object
    session: Callable[[], tuple[str, int]] = field(repr=False)

    @classmethod
    def bind(cls, engine, token):
        """Associar ao controlo já detido pelo anfitrião. Nunca adquire ou renova."""

        def current():
            status = engine.control.status(token)
            controller = status.get("controller") or {}
            generation = controller.get("generation")
            if (
                status.get("in_control") is not True
                or controller.get("role") not in ("OWNER", "ADMIN")
                or type(generation) is not int
                or not 1 <= generation < 2**63
            ):
                raise PermissionError("O controlo do ADEGA não está disponível.")
            return generation

        original = current()

        def credentials():
            if current() != original:
                raise PermissionError("A sessão mudou.")
            return token, original

        return cls(engine, credentials)

    def press(self, button):
        if button not in BUTTONS:
            raise ValueError("Botão desconhecido.")
        action, key, value = BUTTONS[button]
        try:
            token, generation = self.session()
            if (
                not isinstance(token, str)
                or not token
                or type(generation) is not int
                or not 1 <= generation < 2**63
            ):
                return "Sessão ADEGA indisponível."
            result = self.engine.execute(
                token,
                {"generation": generation, "action": action, "args": {key: value}},
            )
        except Exception:  # noqa: BLE001
            # O anfitrião pode incluir dados da sessão nos erros. Nunca repetir o pedido.
            return "Sem confirmação do ADEGA. Verifica a sessão e o estado do leitor."
        if (
            isinstance(result, dict)
            and result.get("status") == "accepted"
            and result.get("action") == action
            and type(result.get("generation")) is int
            and result["generation"] == generation
        ):
            if result.get("mode") == "simulation" and result.get("executed") is False:
                return "Simulação aceite pelo ADEGA."
            if (
                result.get("mode") == "linux-pilot"
                and result.get("executed") is True
                and result.get("dispatch") == "dispatched"
            ):
                return "Comando enviado pelo ADEGA. Verifica o resultado na TV."
        return "Execução não confirmada pelo ADEGA."
