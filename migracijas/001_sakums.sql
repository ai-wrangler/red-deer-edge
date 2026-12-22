CREATE TABLE kameras (
  id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kods          text NOT NULL UNIQUE,
  nosaukums     text NOT NULL,
  baterija      smallint NOT NULL CHECK (baterija BETWEEN 0 AND 100),
  signals       text NOT NULL CHECK (signals IN ('labs', 'vājš', 'nav')),
  pedeja_saite  timestamptz NOT NULL
);

CREATE TABLE briezi (
  id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  numurs     integer NOT NULL UNIQUE CHECK (numurs > 0),
  klase      text NOT NULL CHECK (klase IN ('jauns bullis', 'pieaudzis bullis')),
  cic_no     smallint NOT NULL,
  cic_lidz   smallint NOT NULL,
  pirmoreiz  date NOT NULL,
  seko       boolean NOT NULL DEFAULT false,
  CHECK (cic_no <= cic_lidz)
);

CREATE TABLE apmeklejumi (
  id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kamera_id    integer NOT NULL REFERENCES kameras (id) ON DELETE RESTRICT,
  briedis_id   integer REFERENCES briezi (id) ON DELETE SET NULL,
  laiks        timestamptz NOT NULL,
  suga         text NOT NULL,
  klase        text,
  skaits       smallint NOT NULL DEFAULT 1 CHECK (skaits BETWEEN 1 AND 50),
  drosiba      smallint CHECK (drosiba BETWEEN 0 AND 100),
  statuss      text NOT NULL CHECK (statuss IN ('automātiski', 'jāpārbauda', 'apstiprināts', 'labots')),
  temperatura  smallint CHECK (temperatura BETWEEN -45 AND 45),
  piezime      text NOT NULL DEFAULT '' CHECK (char_length(piezime) <= 300),
  izveidots    timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kamera_id, laiks, suga)
);
CREATE INDEX apmeklejumi_laiks_idx ON apmeklejumi (laiks DESC);
