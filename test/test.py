import os
import json
import boto3
from dotenv import load_dotenv

load_dotenv()

client = boto3.client(
    "bedrock-runtime",
    region_name=os.getenv("AWS_REGION") or "us-east-1",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID") or os.getenv("AWS_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY") or os.getenv("AWS_SECRATE_ACCESS_KEY"),
)

# Test 1: Amazon Titan Embeddings
print("--- Testing Bedrock Titan Embeddings ---")
try:
    embedding_response = client.invoke_model(
        modelId=os.getenv("BEDROCK_EMBED_MODEL"),
        body=json.dumps({
            "inputText": "Hello Amazon Bedrock",
            "dimensions": 1024,
            "normalize": True
        }),
        contentType="application/json",
        accept="application/json"
    )

    embedding_data = json.loads(
        embedding_response["body"].read()
    )

    print("Embedding dimension:", len(embedding_data["embedding"]))
    print("[SUCCESS] Titan Embeddings working!")
except Exception as e:
    print(f"[ERROR] Titan Embeddings: {e}")

# Test 2: Amazon Nova Lite
print("\n--- Testing Bedrock Nova Lite ---")
try:
    chat_response = client.converse(
        modelId=os.getenv("BEDROCK_CHAT_MODEL"),
        messages=[
            {
                "role": "user",
                "content": [
                    {"text": "Explain RAG in one sentence."}
                ]
            }
        ],
        inferenceConfig={"maxTokens": 200}
    )

    print(
        "Nova Response:",
        chat_response["output"]["message"]["content"][0]["text"]
    )
    print("[SUCCESS] Nova Lite working!")
except Exception as e:
    print(f"[ERROR] Nova Lite: {e}")