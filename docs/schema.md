# Schéma de données

Diagramme entité-relation généré depuis les modèles SQLAlchemy de `application/models/` par
[paracelsus](https://github.com/tedivm/paracelsus) (ADR 0009). Ne pas l'éditer à la main :
depuis `application/`, `uv run paracelsus inject ../docs/schema.md` le régénère, et `/verifier`
échoue s'il n'est plus à jour. Les règles d'évolution du schéma sont dans l'ADR 0007.

<!-- BEGIN_SQLALCHEMY_DOCS -->
```mermaid
erDiagram
  contact_distance {
    INTEGER user_a_id PK,FK
    INTEGER user_b_id PK,FK "indexed"
    INTEGER meters
  }

  contact_relation {
    INTEGER user_a_id PK,FK
    INTEGER user_b_id PK,FK "indexed"
    DATETIME created_at
  }

  contact_request {
    INTEGER id PK
    INTEGER requester_id FK "indexed"
    INTEGER recipient_id FK "indexed"
    DATETIME created_at
  }

  email_quota {
    DATE site_day PK
    INTEGER attempts
  }

  loan {
    INTEGER id PK
    INTEGER tool_id FK "indexed"
    INTEGER borrower_id FK "indexed"
    DATE start_date
    DATE end_date
    ENUM status
    VARCHAR(500) message "nullable"
    DATETIME created_at
    DATETIME lent_at "nullable"
    DATETIME returned_at "nullable"
  }

  notification_preference {
    INTEGER user_id PK,FK
    VARCHAR(40) kind PK
    BOOLEAN enabled
    SMALLINT days_before "nullable"
    VARCHAR(10) frequency "nullable"
    DATETIME digest_since "nullable"
    DATETIME updated_at
  }

  outgoing_email {
    INTEGER id PK
    VARCHAR(40) kind
    INTEGER recipient_id FK "indexed"
    INTEGER actor_id FK "nullable"
    INTEGER loan_id FK "nullable"
    INTEGER tool_id FK "nullable"
    INTEGER contact_request_id "nullable"
    ENUM status
    SMALLINT attempts
    DATETIME next_attempt_at
    DATETIME created_at
    DATETIME finished_at "nullable"
    DATETIME period_start "nullable"
    DATETIME period_end "nullable"
  }

  tool {
    INTEGER id PK
    INTEGER owner_id FK "indexed"
    VARCHAR(250) name
    TEXT description
    ENUM condition
    TEXT private_notes "nullable"
    BOOLEAN is_active
    DATETIME created_at
  }

  tool_photo {
    INTEGER tool_id PK,FK
    BLOB content
    VARCHAR(100) content_type
    DATETIME created_at
  }

  user {
    INTEGER id PK
    VARCHAR(250) password
    VARCHAR(250) first_name
    VARCHAR(250) last_name
    VARCHAR(250) email "nullable"
    VARCHAR(250) address "nullable"
    VARCHAR(20) phone "nullable"
    VARCHAR(10) civic_number "nullable"
    VARCHAR(10) unit "nullable"
    VARCHAR(120) street "nullable"
    VARCHAR(100) municipality "nullable"
    VARCHAR(7) postal_code "nullable"
    VARCHAR(2) province "nullable"
    NUMERIC(5-3) latitude "nullable"
    NUMERIC(6-3) longitude "nullable"
    DATETIME deleted_at "nullable"
    DATETIME email_confirmed_at "nullable"
    DATETIME email_confirmation_sent_at "nullable"
    DATETIME password_reset_sent_at "nullable"
    INTEGER session_version
    DATETIME preferences_seen_at "nullable"
  }

  contact_relation ||--o| contact_distance : user_a_id
  contact_relation ||--o| contact_distance : user_b_id
  user ||--o| contact_relation : user_a_id
  user ||--o| contact_relation : user_b_id
  user ||--o{ contact_request : requester_id
  user ||--o{ contact_request : recipient_id
  tool ||--o{ loan : tool_id
  user ||--o{ loan : borrower_id
  user ||--o| notification_preference : user_id
  user ||--o{ outgoing_email : recipient_id
  user ||--o{ outgoing_email : actor_id
  loan ||--o{ outgoing_email : loan_id
  tool ||--o{ outgoing_email : tool_id
  user ||--o{ tool : owner_id
  tool ||--o| tool_photo : tool_id

```
<!-- END_SQLALCHEMY_DOCS -->
