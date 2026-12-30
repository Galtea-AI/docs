import base64
from datetime import datetime

from galtea import Galtea

from _test_helpers import create_test_product

galtea = Galtea(api_key="YOUR_API_KEY")

run_identifier: str = datetime.now().strftime("%Y%m%d%H%M%S%f")

product_id: str = create_test_product(
    galtea,
    name=f"docs-storage-{run_identifier}",
    description="Product that reads uploaded documents",
    capabilities="Read a contract and answer questions about it",
    inabilities="Cannot sign anything",
)

dataset = galtea.datasets.create(
    name=f"storage-dataset-{run_identifier}",
    type="ACCURACY",
    product_id=product_id,
    dataset_file_path="path/to/document_dataset.csv",
)
if dataset is None:
    raise ValueError("dataset from create is None")

test_case = galtea.test_cases.create(
    dataset_id=dataset.id,
    input="Summarize this contract",
    input_file_paths=["path/to/lease-agreement.pdf"],
)
if not test_case.input_files:
    raise ValueError("the created test case carries no file")

# @start upload
uri = galtea.storage.upload("path/to/lease-agreement.pdf")
# @end upload
print(f"Uploaded to {uri.split('?')[0]}")

# @start download
downloaded_path = galtea.storage.download(test_case.input_files[0], output_directory="./.temp")
# @end download

with open("path/to/lease-agreement.pdf", "rb") as original, open(downloaded_path, "rb") as saved:
    if original.read() != saved.read():
        raise ValueError("downloaded bytes do not match the uploaded file")

print(f"Saved {test_case.input_files[0].filename} to {downloaded_path}")

# @start read
document_bytes = galtea.storage.read(test_case.input_files[0])
encoded = base64.b64encode(document_bytes).decode()
# @end read
print(f"Read {len(document_bytes)} bytes, {len(encoded)} once encoded")

with open("path/to/lease-agreement.pdf", "rb") as original:
    if original.read() != document_bytes:
        raise ValueError("read bytes do not match the uploaded file")

# @start attachments
test_case = galtea.test_cases.get(test_case.id)

for attachment in test_case.attachments:
    print(attachment.id, attachment.field, attachment.filename, attachment.size_bytes)
    file_bytes = galtea.storage.read(attachment.uri)
# @end attachments

if len(test_case.attachments) != 1:
    raise ValueError("the test case does not list its one file")
if test_case.attachments[0].field != "input" or not test_case.attachments[0].download_url:
    raise ValueError("the attachment has no field name or no download link")
if file_bytes != document_bytes:
    raise ValueError("the bytes read from the attachment do not match the uploaded file")
