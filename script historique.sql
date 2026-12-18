BEGIN;

CREATE TABLE carriere (
    id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    personnel_id     integer NOT NULL REFERENCES personnel(id) ON DELETE RESTRICT,
    date_evenement   date    NOT NULL,              -- date réelle de l'événement
    type_evenement   text    NOT NULL CHECK (type_evenement IN (
                        'DIPLOME_OBTENU','DIPLOME_RETIRE',
                        'TITRE_ATTRIBUE','TITRE_RETIRE',
                        'AFFECTATION','CHANGEMENT_POSTE','FIN_AFFECTATION',
                        'AFFECTATION_ANNULEE','CORRECTION')),
    description      text    NOT NULL,
    poste_id         integer REFERENCES poste(id)    ON DELETE RESTRICT,
    ancien_poste_id  integer REFERENCES poste(id)    ON DELETE RESTRICT,
    titre_id         integer REFERENCES titre(id)    ON DELETE RESTRICT,
    diplome_id       integer REFERENCES diplome(id)  ON DELETE RESTRICT,
    source_table     text    NOT NULL,
    source_id        integer,
    utilisateur_id   integer REFERENCES utilisateur(id) ON DELETE RESTRICT,
    date_saisie      timestamptz NOT NULL DEFAULT now()  -- date d'enregistrement
);
CREATE INDEX ix_carriere_personnel ON carriere (personnel_id, date_evenement, id);

CREATE FUNCTION fn_journal_ajout_seul() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'La table % est en ajout seul (% interdit).', TG_TABLE_NAME, TG_OP
        USING ERRCODE = 'insufficient_privilege';
END $$;

CREATE TRIGGER trg_carriere_ajout_seul
    BEFORE UPDATE OR DELETE ON carriere
    FOR EACH ROW EXECUTE FUNCTION fn_journal_ajout_seul();
CREATE TRIGGER trg_carriere_sans_truncate
    BEFORE TRUNCATE ON carriere
    FOR EACH STATEMENT EXECUTE FUNCTION fn_journal_ajout_seul();

CREATE FUNCTION fn_carriere_log(
    p_personnel integer, p_date date, p_type text, p_desc text,
    p_source text, p_source_id integer,
    p_poste integer DEFAULT NULL, p_ancien integer DEFAULT NULL,
    p_titre integer DEFAULT NULL, p_diplome integer DEFAULT NULL
) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
BEGIN
    INSERT INTO carriere (personnel_id, date_evenement, type_evenement, description,
                          poste_id, ancien_poste_id, titre_id, diplome_id,
                          source_table, source_id, utilisateur_id)
    VALUES (p_personnel, p_date, p_type, p_desc,
            p_poste, p_ancien, p_titre, p_diplome,
            p_source, p_source_id,
            NULLIF(current_setting('app.utilisateur_id', true), '')::integer);
END $$;

CREATE FUNCTION fn_affectation_cloture() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM set_config('app.cloture_auto', '1', true);
    UPDATE affectation
       SET date_fin = NEW.date_debut - 1
     WHERE personnel_id = NEW.personnel_id
       AND date_fin IS NULL
       AND date_debut < NEW.date_debut;
    PERFORM set_config('app.cloture_auto', '', true);
    RETURN NEW;
END $$;

CREATE TRIGGER trg_affectation_cloture
    BEFORE INSERT ON affectation
    FOR EACH ROW EXECUTE FUNCTION fn_affectation_cloture();

-- 3b. Journalisation : première prise de poste, changement, fin, correction, annulation
CREATE FUNCTION fn_carriere_affectation() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_prev integer;
    v_new  text;
    v_old  text;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT a.poste_id INTO v_prev
          FROM affectation a
         WHERE a.personnel_id = NEW.personnel_id
           AND a.id <> NEW.id
           AND a.date_debut < NEW.date_debut
         ORDER BY a.date_debut DESC
         LIMIT 1;
        SELECT designation INTO v_new FROM poste WHERE id = NEW.poste_id;

        IF v_prev IS NOT NULL AND v_prev <> NEW.poste_id THEN
            SELECT designation INTO v_old FROM poste WHERE id = v_prev;
            PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_debut, 'CHANGEMENT_POSTE',
                'Passage de « ' || v_old || ' » à « ' || v_new || ' »',
                'affectation', NEW.id, NEW.poste_id, v_prev);
        ELSE
            PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_debut, 'AFFECTATION',
                'Prise de poste : « ' || v_new || ' »',
                'affectation', NEW.id, NEW.poste_id);
        END IF;

        IF NEW.date_fin IS NOT NULL THEN       -- affectation déjà terminée (reprise d'historique)
            PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_fin, 'FIN_AFFECTATION',
                'Fin de poste : « ' || v_new || ' »',
                'affectation', NEW.id, NEW.poste_id);
        END IF;

    ELSIF TG_OP = 'UPDATE' THEN
        IF current_setting('app.cloture_auto', true) = '1' THEN
            RETURN NULL;                       -- clôture déjà couverte par CHANGEMENT_POSTE
        END IF;
        SELECT designation INTO v_new FROM poste WHERE id = NEW.poste_id;

        IF OLD.date_fin IS NULL AND NEW.date_fin IS NOT NULL THEN
            PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_fin, 'FIN_AFFECTATION',
                'Fin de poste : « ' || v_new || ' »',
                'affectation', NEW.id, NEW.poste_id);
        ELSIF OLD.poste_id <> NEW.poste_id OR OLD.date_debut <> NEW.date_debut
              OR OLD.date_fin IS DISTINCT FROM NEW.date_fin THEN
            PERFORM fn_carriere_log(NEW.personnel_id, current_date, 'CORRECTION',
                'Correction de l''affectation « ' || v_new || ' »',
                'affectation', NEW.id, NEW.poste_id);
        END IF;

    ELSE  -- DELETE
        SELECT designation INTO v_old FROM poste WHERE id = OLD.poste_id;
        PERFORM fn_carriere_log(OLD.personnel_id, current_date, 'AFFECTATION_ANNULEE',
            'Affectation annulée : « ' || v_old || ' »',
            'affectation', OLD.id, OLD.poste_id);
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER trg_carriere_affectation
    AFTER INSERT OR UPDATE OR DELETE ON affectation
    FOR EACH ROW EXECUTE FUNCTION fn_carriere_affectation();

CREATE FUNCTION fn_carriere_diplome() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE v text;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT designation INTO v FROM diplome WHERE id = NEW.diplome_id;
        PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_obtention, 'DIPLOME_OBTENU',
            'Obtention : ' || v, 'personnel_diplome', NEW.id,
            p_diplome => NEW.diplome_id);
    ELSE
        SELECT designation INTO v FROM diplome WHERE id = OLD.diplome_id;
        PERFORM fn_carriere_log(OLD.personnel_id, current_date, 'DIPLOME_RETIRE',
            'Diplôme retiré du dossier : ' || v, 'personnel_diplome', OLD.id,
            p_diplome => OLD.diplome_id);
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER trg_carriere_diplome
    AFTER INSERT OR DELETE ON personnel_diplome
    FOR EACH ROW EXECUTE FUNCTION fn_carriere_diplome();

CREATE FUNCTION fn_carriere_titre() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE v text;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT designation INTO v FROM titre WHERE id = NEW.titre_id;
        PERFORM fn_carriere_log(NEW.personnel_id, NEW.date_attribution, 'TITRE_ATTRIBUE',
            'Titre attribué : ' || v, 'personnel_titre', NEW.id,
            p_titre => NEW.titre_id);
    ELSE
        SELECT designation INTO v FROM titre WHERE id = OLD.titre_id;
        PERFORM fn_carriere_log(OLD.personnel_id, current_date, 'TITRE_RETIRE',
            'Titre retiré : ' || v, 'personnel_titre', OLD.id,
            p_titre => OLD.titre_id);
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER trg_carriere_titre
    AFTER INSERT OR DELETE ON personnel_titre
    FOR EACH ROW EXECUTE FUNCTION fn_carriere_titre();

DROP VIEW IF EXISTS v_carriere;
CREATE VIEW v_carriere AS
SELECT c.personnel_id,
       p.nom || ' ' || p.prenom AS personnel,
       c.date_evenement,
       c.type_evenement,
       c.description AS libelle,
       c.date_saisie
FROM carriere c
JOIN personnel p ON p.id = c.personnel_id;

REVOKE ALL ON carriere FROM PUBLIC;
GRANT SELECT ON carriere, v_carriere TO app_gestionnaire, app_consultation;
GRANT SELECT ON carriere TO app_admin;

COMMIT;