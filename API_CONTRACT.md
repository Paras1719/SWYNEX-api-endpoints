# Inventory API contract (v1)

Base URL: `http://127.0.0.1:8000`. Requests and responses are JSON.

## Item
| Field | Type | Rule |
|---|---|---|
| sku | string | `SKU-` + 3 digits; unique; cannot be changed |
| name | string | 1-100 characters, not blank |
| quantity | integer | 0 to 1,000,000,000 |
| reorder_level | integer | 0 to 1,000,000,000 |
| role | string | `owner`, `requester` or `agent` |
| low_stock | boolean | response only: quantity <= reorder_level |

## Routes
| Method and path | Request | Success | Errors |
|---|---|---|---|
| GET /items | optional `?low_stock=true` or `false` | 200 `{count, items}` | 400 |
| GET /items/{sku} | none | 200 item | 404 |
| POST /items | all 5 fields | 201 item + `Location` header | 400, 409, 413, 415, 422 |
| PATCH /items/{sku} | 1 or more of name, quantity, reorder_level, role | 200 item | 400, 404, 413, 415, 422 |

## Error codes
| Code | Meaning |
|---|---|
| 400 | Bad query, bad Content-Length, or JSON that is empty, malformed or not an object |
| 404 | Unknown route or SKU |
| 405 | PUT, DELETE, or a method the route does not support (`Allow` header lists valid ones) |
| 409 | POST with an existing SKU |
| 413 | Body over 10,000 bytes |
| 415 | POST/PATCH without `Content-Type: application/json` |
| 422 | A field is missing, unknown or invalid |

Error body: `{"error": "validation failed", "details": ["quantity: integer from 0 to 1000000000"]}`

## Example
`POST /items`
`{"sku":"SKU-009","name":"Sample D","quantity":2,"reorder_level":5,"role":"agent"}`

`201`
`{"sku":"SKU-009","name":"Sample D","quantity":2,"reorder_level":5,"role":"agent","low_stock":true}`
