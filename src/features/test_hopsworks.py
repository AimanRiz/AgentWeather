import os
import hopsworks
from dotenv import load_dotenv

load_dotenv()

project = hopsworks.login(
    project="agentweather_aimanrizwan",
    api_key_value=os.getenv("HOPSWORKS_KEY"),
)
print("Connected to project:", project.name)

fs = project.get_feature_store()
print("Feature store ready:", fs.name)