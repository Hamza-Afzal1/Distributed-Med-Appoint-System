from backend.api_client import HospitalApiClient
from backend.config import API_MODE, GATEWAY_URL, HOSPITAL_NODES
from frontend.main_app import MedNetApp


def main() -> None:
    base_url = HOSPITAL_NODES["H1"].api_base_url if API_MODE == "mesh" else GATEWAY_URL
    client = HospitalApiClient(base_url=base_url, api_mode=API_MODE)
    app = MedNetApp(client)
    app.mainloop()


if __name__ == "__main__":
    main()
