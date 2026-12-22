-- Usuários, grupos, programas, papéis, unidades e preferências.
-- Derivado do Adianti Framework (Adianti Solutions Ltd.), licença no LICENSE-ORIGEM
-- Copyright (c) 2006 Adianti Solutions Ltd. (http://www.adianti.com.br)
-- Modificado em 2026 por Erik Zilli: vale para PostgreSQL e SQLite (ver app/database/migracoes.py).

CREATE TABLE system_group (
    id integer PRIMARY KEY,
    name varchar(256)
);

CREATE TABLE system_program (
    id integer PRIMARY KEY,
    name varchar(256),
    controller varchar(256)
);

CREATE TABLE system_unit (
    id integer PRIMARY KEY,
    name varchar(256),
    connection_name varchar(256),
    custom_code varchar(256)
);

CREATE TABLE system_role (
    id integer PRIMARY KEY,
    name varchar(256),
    custom_code varchar(256)
);

CREATE TABLE system_preference (
    id varchar(256) PRIMARY KEY NOT NULL,
    value text
);

CREATE TABLE system_users (
    id integer PRIMARY KEY,
    name varchar(256),
    login varchar(256) NOT NULL,
    password varchar(256),
    email varchar(256),
    accepted_term_policy char(1),
    phone varchar(256),
    address varchar(256),
    function_name varchar(256),
    about text,
    accepted_term_policy_at varchar(20),
    accepted_term_policy_data text,
    frontpage_id integer,
    system_unit_id integer REFERENCES system_unit(id),
    active char(1),
    custom_code varchar(256),
    otp_secret varchar(256),
    FOREIGN KEY (frontpage_id) REFERENCES system_program(id)
);

CREATE TABLE system_user_unit (
    id integer PRIMARY KEY,
    system_user_id integer,
    system_unit_id integer,
    FOREIGN KEY (system_user_id) REFERENCES system_users(id),
    FOREIGN KEY (system_unit_id) REFERENCES system_unit(id)
);

CREATE TABLE system_user_group (
    id integer PRIMARY KEY,
    system_user_id integer,
    system_group_id integer,
    FOREIGN KEY (system_user_id) REFERENCES system_users(id),
    FOREIGN KEY (system_group_id) REFERENCES system_group(id)
);

CREATE TABLE system_user_role (
    id integer PRIMARY KEY,
    system_user_id integer,
    system_role_id integer,
    FOREIGN KEY (system_user_id) REFERENCES system_users(id),
    FOREIGN KEY (system_role_id) REFERENCES system_role(id)
);

CREATE TABLE system_group_program (
    id integer PRIMARY KEY,
    system_group_id integer,
    system_program_id integer,
    FOREIGN KEY (system_group_id) REFERENCES system_group(id),
    FOREIGN KEY (system_program_id) REFERENCES system_program(id)
);

CREATE TABLE system_user_program (
    id integer PRIMARY KEY,
    system_user_id integer,
    system_program_id integer,
    FOREIGN KEY (system_user_id) REFERENCES system_users(id),
    FOREIGN KEY (system_program_id) REFERENCES system_program(id)
);

CREATE TABLE system_user_old_password (
    id integer PRIMARY KEY,
    system_user_id integer,
    password varchar(256),
    created_at varchar(20),
    FOREIGN KEY (system_user_id) REFERENCES system_users(id)
);

CREATE TABLE system_program_method_role (
    id integer PRIMARY KEY,
    system_program_id integer,
    system_role_id integer,
    method_name varchar(256),
    FOREIGN KEY (system_program_id) REFERENCES system_program(id),
    FOREIGN KEY (system_role_id) REFERENCES system_role(id)
);

CREATE INDEX sys_user_program_idx ON system_users(frontpage_id);
CREATE INDEX sys_user_group_group_idx ON system_user_group(system_group_id);
CREATE INDEX sys_user_group_user_idx ON system_user_group(system_user_id);
CREATE INDEX sys_group_program_program_idx ON system_group_program(system_program_id);
CREATE INDEX sys_group_program_group_idx ON system_group_program(system_group_id);
CREATE INDEX sys_user_program_program_idx ON system_user_program(system_program_id);
CREATE INDEX sys_user_program_user_idx ON system_user_program(system_user_id);
CREATE UNIQUE INDEX sys_users_login_idx ON system_users(login);
CREATE INDEX sys_users_name_idx ON system_users(name);
CREATE INDEX sys_group_name_idx ON system_group(name);
CREATE INDEX sys_program_name_idx ON system_program(name);
CREATE INDEX sys_program_controller_idx ON system_program(controller);
CREATE INDEX sys_unit_name_idx ON system_unit(name);
CREATE INDEX sys_role_name_idx ON system_role(name);
CREATE INDEX sys_user_unit_user_idx ON system_user_unit(system_user_id);
CREATE INDEX sys_user_unit_unit_idx ON system_user_unit(system_unit_id);
CREATE INDEX sys_user_role_user_idx ON system_user_role(system_user_id);
CREATE INDEX sys_user_role_role_idx ON system_user_role(system_role_id);
CREATE INDEX sys_user_old_password_user_idx ON system_user_old_password(system_user_id);
CREATE INDEX sys_program_method_role_program_idx ON system_program_method_role(system_program_id);
CREATE INDEX sys_program_method_role_role_idx ON system_program_method_role(system_role_id);
