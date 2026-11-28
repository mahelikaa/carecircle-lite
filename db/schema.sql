CREATE TABLE care_recipient (
    id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        TEXT NOT NULL,
    timezone    TEXT NOT NULL DEFAULT 'Asia/Kolkata',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE family_member (
    id                 INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    care_recipient_id  INT NOT NULL REFERENCES care_recipient(id),
    name               TEXT NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE task (
    id                 INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    care_recipient_id  INT NOT NULL REFERENCES care_recipient(id),
    title              TEXT NOT NULL,
    category           TEXT NOT NULL DEFAULT 'other'
                       CHECK (category IN ('medicine', 'appointment', 'call', 'other')),
    due_at             TIMESTAMPTZ NOT NULL,
    status             TEXT NOT NULL DEFAULT 'pending'
                       CHECK (status IN ('pending', 'done')),
    completed_by       INT REFERENCES family_member(id),
    completed_at       TIMESTAMPTZ,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT done_has_who_and_when CHECK (
        (status = 'done') = (completed_by IS NOT NULL AND completed_at IS NOT NULL)
    )
);

CREATE INDEX task_recipient_due_idx ON task (care_recipient_id, due_at);

CREATE TABLE ai_interaction (
    id                 INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    care_recipient_id  INT NOT NULL REFERENCES care_recipient(id),
    question           TEXT NOT NULL,
    context            JSONB NOT NULL,
    answer             TEXT NOT NULL,
    latency_ms         INT NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);