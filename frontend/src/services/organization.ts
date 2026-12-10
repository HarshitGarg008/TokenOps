import api from "./api";

import type {
  OrganizationMember,
  Team,
  TeamCreate,
  APIKey,
  APIKeyCreate,
  APIKeyCreated,
} from "@/types/organization";

export const organizationService = {
  async getMembers(organizationId: string) {
    const { data } = await api.get<OrganizationMember[]>(
      `/organizations/${organizationId}/members`
    );

    return data;
  },

  async getTeams(organizationId: string) {
    const { data } = await api.get<Team[]>(
      `/organizations/${organizationId}/teams`
    );

    return data;
  },

  async createTeam(
    organizationId: string,
    request: TeamCreate
  ) {
    const { data } = await api.post<Team>(
      `/organizations/${organizationId}/teams`,
      request
    );

    return data;
  },

  async getAPIKeys(organizationId: string) {
    const { data } = await api.get<APIKey[]>(
      `/organizations/${organizationId}/api-keys`
    );

    return data;
  },

  async createAPIKey(
    organizationId: string,
    request: APIKeyCreate
  ) {
    const { data } = await api.post<APIKeyCreated>(
      `/organizations/${organizationId}/api-keys`,
      request
    );

    return data;
  },

  async revokeAPIKey(
    organizationId: string,
    apiKeyId: string
  ) {
    await api.delete(
      `/organizations/${organizationId}/api-keys/${apiKeyId}`
    );
  },
};