-- Applied by the Phase 1 migration. Statements are separated by the marker line below (asyncpg runs one at a time).
-- statement
CREATE OR REPLACE FUNCTION audit_log_reject_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_log is append-only: % is not allowed', TG_OP USING ERRCODE = 'restrict_violation';
END;
$$ LANGUAGE plpgsql
-- statement
DROP TRIGGER IF EXISTS audit_log_append_only ON audit_log
-- statement
CREATE TRIGGER audit_log_append_only BEFORE UPDATE OR DELETE ON audit_log
    FOR EACH ROW EXECUTE FUNCTION audit_log_reject_change()
