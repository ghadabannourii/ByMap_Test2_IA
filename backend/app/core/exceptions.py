"""
Exceptions de base de l'application.

Ces exceptions sont des classes Python ordinaires — elles ne dépendent
ni de FastAPI ni de SQLAlchemy. Les couches supérieures (présentation)
les capturent et les traduisent en réponses HTTP appropriées.

Hiérarchie :
    AppException
    ├── NotFoundError       → HTTP 404
    ├── ValidationError     → HTTP 422
    ├── ConflictError       → HTTP 409
    └── ExternalServiceError → HTTP 502
"""


class AppException(Exception):
    """
    Classe de base pour toutes les exceptions métier de l'application.
    Chaque exception porte un message lisible par l'utilisateur final.
    """

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(AppException):
    """
    Ressource introuvable.
    Exemple : offre avec l'identifiant donné inexistante en base.
    """

    def __init__(self, resource: str, identifier: str | int) -> None:
        self.resource = resource
        self.identifier = identifier
        super().__init__(f"{resource} introuvable : {identifier}")


class ValidationError(AppException):
    """
    Données métier invalides selon les règles du domaine.
    Distinct de la validation Pydantic (erreur de format) :
    ici, la structure est valide mais la valeur enfreint une règle métier.
    Exemple : date de fin antérieure à la date de début.
    """

    def __init__(self, message: str, field: str | None = None) -> None:
        self.field = field
        super().__init__(message)


class ConflictError(AppException):
    """
    Opération impossible en raison de l'état actuel de la ressource.
    Exemple : tenter d'approuver une offre déjà approuvée.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ExternalServiceError(AppException):
    """
    Le service externe (LLM provider) n'a pas répondu correctement.
    Exemple : timeout Groq, réponse JSON invalide d'Ollama.
    """

    def __init__(self, service: str, detail: str) -> None:
        self.service = service
        self.detail = detail
        super().__init__(f"Erreur du service {service} : {detail}")
