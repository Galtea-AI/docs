# Compare a document with the specifications of a product
galtea products regenerate-config YOUR_PRODUCT_ID 'productSpecs: [@spec.md]'

# Generate a description and specifications for a new product, from two documents
galtea products generate-config 'userDescription: Answers refund questions, productSpecs: [@spec.md, @policy.pdf]'

# A long description: JSON on stdin
echo '{"userDescription": "Answers refund, delivery and warranty questions", "productSpecs": ["@spec.md"]}' | galtea products generate-config
