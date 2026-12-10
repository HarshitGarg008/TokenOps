export interface OrganizationMember {
  id: string;
  full_name: string;
  email: string;
  role: "owner" | "admin" | "member" | "viewer";
  is_active: boolean;
}

export interface Team {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TeamCreate {
  name: string;
  description?: string | null;
}

export interface APIKey {
  id: string;
  organization_id: string;
  team_id: string | null;
  name: string;
  key_prefix: string;
  is_active: boolean;
  created_at: string;
  revoked_at: string | null;
}

export interface APIKeyCreate {
  name: string;
  team_id?: string | null;
}

export interface APIKeyCreated extends APIKey {
  api_key: string;
}