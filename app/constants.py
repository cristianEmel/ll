from enum import Enum


class ConversationStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ConversationChannel(Enum):
    WHATSAPP = "whatsapp"
    EMAIL = "email"


class AgentSex(Enum):
    MALE = "male"
    FEMALE = "female"


class DataSource(Enum):
    LIVE_AGENT = "live_agent"
    MESSAGE_BIRD = "message_bird"


class TemplateAction(str, Enum):
    INTENCION = "intencion"
    INICIO = "inicio"
    FIN = "fin"
    OTRO = "otro"
    CAMBIARPLAN = "cambiarplan"
    NUEVOSERVICIO = "nuevoservicio"
    SALDO = "saldo"
    BOLETASIMPAGAS = "boletasimpagas"
    ULTIMABOLETA = "ultimaboleta"


class ProviderEnum(str, Enum):
    OLLAMA = "ollama"
    LLMSTUDIO = "llmstudio"
    ROUTELLM = "routellm"


class ChatRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


# Magic string constants
CHAT_ROLE_USER = "user"
CHAT_ROLE_ASSISTANT = "assistant"
CHAT_ROLE_SYSTEM = "system"

# Role labels for display
ROLE_LABEL_CLIENTE = "Cliente"
ROLE_LABEL_ASISTENTE = "Asistente"
