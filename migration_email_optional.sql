-- Сделать email необязательным, чтобы регистрация по логину/паролю работала.
-- Запускайте один раз в вашей БД (psql -d social_network -f migration_email_optional.sql)

ALTER TABLE users
  ALTER COLUMN email DROP NOT NULL;

