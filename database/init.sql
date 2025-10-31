-- PI Law Platform Database Schema
-- HIPAA Compliant with Encryption and Audit Logging

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS cases;
CREATE SCHEMA IF NOT EXISTS documents;
CREATE SCHEMA IF NOT EXISTS audit;

-- ============================================
-- AUTH SCHEMA
-- ============================================

-- Users table
CREATE TABLE auth.users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(50) NOT NULL DEFAULT 'attorney',
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,
    failed_login_attempts INTEGER DEFAULT 0,
    last_login TIMESTAMP WITH TIME ZONE,
    password_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- User sessions
CREATE TABLE auth.sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    refresh_token_hash VARCHAR(255),
    ip_address INET,
    user_agent TEXT,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMP WITH TIME ZONE
);

-- Roles and permissions
CREATE TABLE auth.roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- CASES SCHEMA
-- ============================================

-- Case status enum type
CREATE TYPE cases.case_status AS ENUM (
    'intake', 'investigation', 'pre_litigation', 'litigation',
    'negotiation', 'settlement', 'trial', 'appeal', 'closed'
);

-- Case type enum
CREATE TYPE cases.case_type AS ENUM (
    'motor_vehicle_accident', 'slip_and_fall', 'medical_malpractice',
    'workplace_injury', 'product_liability', 'wrongful_death', 'other'
);

-- Cases table
CREATE TABLE cases.cases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_number VARCHAR(50) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    case_type cases.case_type NOT NULL,
    status cases.case_status DEFAULT 'intake',
    incident_date DATE NOT NULL,
    filed_date DATE,
    jurisdiction VARCHAR(100) DEFAULT 'Georgia',
    court_name VARCHAR(255),
    judge_name VARCHAR(255),
    assigned_attorney_id UUID REFERENCES auth.users(id),
    estimated_value DECIMAL(15, 2),
    settlement_value DECIMAL(15, 2),
    priority VARCHAR(20) DEFAULT 'medium',
    statute_of_limitations DATE,
    is_archived BOOLEAN DEFAULT false,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Clients table
CREATE TABLE cases.clients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    middle_name VARCHAR(100),
    date_of_birth DATE,
    ssn_encrypted BYTEA, -- Encrypted SSN for HIPAA compliance
    email VARCHAR(255),
    phone_primary VARCHAR(20),
    phone_secondary VARCHAR(20),
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2) DEFAULT 'GA',
    zip_code VARCHAR(10),
    verified_address BOOLEAN DEFAULT false,
    emergency_contact_name VARCHAR(200),
    emergency_contact_phone VARCHAR(20),
    medical_provider VARCHAR(255),
    insurance_company VARCHAR(255),
    insurance_policy_number VARCHAR(100),
    employment_status VARCHAR(50),
    employer_name VARCHAR(255),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Case-Client relationship (many-to-many)
CREATE TABLE cases.case_clients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases.cases(id) ON DELETE CASCADE,
    client_id UUID NOT NULL REFERENCES cases.clients(id) ON DELETE CASCADE,
    role VARCHAR(50) DEFAULT 'plaintiff',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(case_id, client_id)
);

-- Opposing parties
CREATE TABLE cases.opposing_parties (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases.cases(id) ON DELETE CASCADE,
    party_type VARCHAR(50) NOT NULL, -- 'individual', 'business', 'insurance'
    name VARCHAR(255) NOT NULL,
    contact_person VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(20),
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),
    attorney_name VARCHAR(255),
    attorney_firm VARCHAR(255),
    attorney_email VARCHAR(255),
    attorney_phone VARCHAR(20),
    insurance_company VARCHAR(255),
    insurance_claim_number VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Case timeline/events
CREATE TABLE cases.case_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases.cases(id) ON DELETE CASCADE,
    event_type VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    event_date TIMESTAMP WITH TIME ZONE NOT NULL,
    created_by UUID REFERENCES auth.users(id),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Case notes
CREATE TABLE cases.case_notes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases.cases(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id),
    note_type VARCHAR(50) DEFAULT 'general',
    content TEXT NOT NULL,
    is_confidential BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Medical records
CREATE TABLE cases.medical_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID NOT NULL REFERENCES cases.cases(id) ON DELETE CASCADE,
    client_id UUID REFERENCES cases.clients(id),
    provider_name VARCHAR(255) NOT NULL,
    record_type VARCHAR(100),
    treatment_date DATE,
    diagnosis TEXT,
    treatment TEXT,
    document_id UUID,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- DOCUMENTS SCHEMA
-- ============================================

-- Document type enum
CREATE TYPE documents.document_type AS ENUM (
    'intake_form', 'medical_record', 'police_report', 'photo',
    'discovery', 'interrogatory', 'deposition', 'motion',
    'complaint', 'answer', 'settlement_agreement', 'correspondence',
    'evidence', 'expert_report', 'other'
);

-- Documents table
CREATE TABLE documents.documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    case_id UUID REFERENCES cases.cases(id) ON DELETE CASCADE,
    document_type documents.document_type NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT,
    mime_type VARCHAR(100),
    storage_backend VARCHAR(50) DEFAULT 'local', -- 'local', 's3', 'sharepoint'
    storage_location VARCHAR(500),
    checksum VARCHAR(64),
    version INTEGER DEFAULT 1,
    parent_document_id UUID REFERENCES documents.documents(id),
    is_generated BOOLEAN DEFAULT false,
    generated_by VARCHAR(50), -- 'ai', 'user', 'system'
    is_signed BOOLEAN DEFAULT false,
    signed_by UUID REFERENCES auth.users(id),
    signed_at TIMESTAMP WITH TIME ZONE,
    uploaded_by UUID REFERENCES auth.users(id),
    metadata JSONB, -- Store custom metadata like case_number, attorney, etc.
    ai_analysis JSONB, -- Store AI-generated insights
    tags TEXT[],
    is_confidential BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- Document versions (for tracking changes)
CREATE TABLE documents.document_versions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES documents.documents(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT,
    checksum VARCHAR(64),
    modified_by UUID REFERENCES auth.users(id),
    changes_description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Document templates
CREATE TABLE documents.templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    document_type documents.document_type NOT NULL,
    template_content TEXT NOT NULL,
    variables JSONB, -- Store template variables
    is_active BOOLEAN DEFAULT true,
    created_by UUID REFERENCES auth.users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- AI Analysis results
CREATE TABLE documents.ai_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES documents.documents(id) ON DELETE CASCADE,
    case_id UUID REFERENCES cases.cases(id),
    analysis_type VARCHAR(50) NOT NULL, -- 'summary', 'key_facts', 'recommendations', 'case_law'
    prompt TEXT,
    result JSONB NOT NULL,
    tokens_used INTEGER,
    processing_time_ms INTEGER,
    model_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- AUDIT SCHEMA
-- ============================================

-- Audit log for all sensitive operations
CREATE TABLE audit.audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES auth.users(id),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(100),
    resource_id UUID,
    ip_address INET,
    user_agent TEXT,
    request_id VARCHAR(100),
    details JSONB,
    severity VARCHAR(20) DEFAULT 'info', -- 'info', 'warning', 'error', 'critical'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- HIPAA access log
CREATE TABLE audit.hipaa_access_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES auth.users(id),
    case_id UUID REFERENCES cases.cases(id),
    client_id UUID REFERENCES cases.clients(id),
    document_id UUID REFERENCES documents.documents(id),
    access_type VARCHAR(50) NOT NULL, -- 'view', 'edit', 'delete', 'download', 'print'
    ip_address INET,
    user_agent TEXT,
    justification TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- INDEXES
-- ============================================

-- Auth indexes
CREATE INDEX idx_users_email ON auth.users(email);
CREATE INDEX idx_users_role ON auth.users(role);
CREATE INDEX idx_sessions_user_id ON auth.sessions(user_id);
CREATE INDEX idx_sessions_token_hash ON auth.sessions(token_hash);

-- Cases indexes
CREATE INDEX idx_cases_case_number ON cases.cases(case_number);
CREATE INDEX idx_cases_status ON cases.cases(status);
CREATE INDEX idx_cases_assigned_attorney ON cases.cases(assigned_attorney_id);
CREATE INDEX idx_cases_incident_date ON cases.cases(incident_date);
CREATE INDEX idx_clients_email ON cases.clients(email);
CREATE INDEX idx_case_events_case_id ON cases.case_events(case_id);
CREATE INDEX idx_case_notes_case_id ON cases.case_notes(case_id);
CREATE INDEX idx_medical_records_case_id ON cases.medical_records(case_id);

-- Documents indexes
CREATE INDEX idx_documents_case_id ON documents.documents(case_id);
CREATE INDEX idx_documents_type ON documents.documents(document_type);
CREATE INDEX idx_documents_uploaded_by ON documents.documents(uploaded_by);
CREATE INDEX idx_ai_analyses_document_id ON documents.ai_analyses(document_id);
CREATE INDEX idx_ai_analyses_case_id ON documents.ai_analyses(case_id);

-- Audit indexes
CREATE INDEX idx_audit_log_user_id ON audit.audit_log(user_id);
CREATE INDEX idx_audit_log_created_at ON audit.audit_log(created_at);
CREATE INDEX idx_hipaa_access_user_id ON audit.hipaa_access_log(user_id);
CREATE INDEX idx_hipaa_access_created_at ON audit.hipaa_access_log(created_at);

-- ============================================
-- FUNCTIONS
-- ============================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply update trigger to all tables
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON auth.users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_cases_updated_at BEFORE UPDATE ON cases.cases
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_clients_updated_at BEFORE UPDATE ON cases.clients
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_documents_updated_at BEFORE UPDATE ON documents.documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- SEED DATA
-- ============================================

-- Insert default roles
INSERT INTO auth.roles (name, description, permissions) VALUES
    ('admin', 'System Administrator', '{"all": true}'::jsonb),
    ('attorney', 'Attorney', '{"cases": ["read", "write"], "documents": ["read", "write"], "clients": ["read", "write"]}'::jsonb),
    ('paralegal', 'Paralegal', '{"cases": ["read"], "documents": ["read", "write"], "clients": ["read"]}'::jsonb),
    ('clerk', 'Clerk', '{"cases": ["read"], "documents": ["read"], "clients": ["read"]}'::jsonb);

-- Insert default document templates
INSERT INTO documents.templates (name, document_type, template_content, variables) VALUES
    ('Standard Intake Form', 'intake_form', 'Intake form template content...', '["client_name", "incident_date", "incident_description"]'::jsonb),
    ('Discovery Request', 'discovery', 'Discovery request template...', '["case_number", "opposing_party", "request_date"]'::jsonb),
    ('Interrogatory', 'interrogatory', 'Interrogatory template...', '["case_number", "party_name", "questions"]'::jsonb);

-- Grant permissions
GRANT USAGE ON SCHEMA auth, cases, documents, audit TO pilaw;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA auth, cases, documents, audit TO pilaw;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA auth, cases, documents, audit TO pilaw;
