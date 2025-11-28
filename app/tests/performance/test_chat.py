import requests
from faker import Faker
from deepeval.metrics import ExactMatchMetric
from deepeval.test_case import LLMTestCase

# Initialize Faker
fake = Faker('es_CL')  # Chilean Spanish locale

# Load dataset
#df = pd.read_csv("app/data/example_data.csv", sep=";")

# Set endpoints
BASE_URL = "http://localhost:8003"
START_ENDPOINT = f"{BASE_URL}/chat"

# Create metric
metric = ExactMatchMetric()

# Function to generate fake conversation start data
def generate_fake_start_data():
    return {
        "customer": {
            "customer_id": fake.random_int(min=10000, max=99999),
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "type_customer": fake.random_int(min=1, max=2),
            "document_number": fake.rut(),
            "email": fake.email(),
            "phone": fake.phone_number(),
            "address": fake.street_address(),
            "address_brujula_id": fake.random_int(min=1000, max=9999),
            "complement_direction": f"Depto {fake.random_int(min=1, max=500)}"
        },
        "environment": {
            "url": fake.url(),
            "token": fake.sha256()
        },
        "channel": "whatsapp",
        "agent_id": 1,
        "status": "active"
    }

from deepeval.metrics import GEval, AnswerRelevancyMetric
from deepeval.test_case import LLMTestCase

welcome_metric = GEval(
    model="gpt-4o-mini",
    criteria="""
Evalúa si la respuesta del chatbot cumple con lo siguiente:
1. Es un mensaje de bienvenida claro y educado.
2. Está completamente en español.
3. Menciona el nombre del cliente si está disponible.
4. Invita al usuario a explicar su consulta.
5. Tiene un tono amable y profesional.
""",
    name="Evaluación en español",
    evaluation_params=["correctness"],
)

relevancia = AnswerRelevancyMetric()

for _ in range(10):
    start_data = generate_fake_start_data()
    resp = requests.post(START_ENDPOINT, json=start_data).json()

    actual_msg = resp["message"]

    test_case = LLMTestCase(
        input="Inicio de conversación.",
        actual_output=actual_msg,
        expected_output="",  # no fixed text needed
        metadata={"customer": start_data["customer"]}
    )

    welcome_metric.measure(test_case=test_case)
    relevancia.measure(test_case=test_case)

    print("Mensaje:", actual_msg)
    print("Welcome Score:", welcome_metric.score)
    print("Relevancia Score:", relevancia.score)
    print("----------------------")