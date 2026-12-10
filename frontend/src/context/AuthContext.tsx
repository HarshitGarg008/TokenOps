import {
  createContext,
  useState,
  useEffect,
  type ReactNode,
} from "react";

import { useQueryClient } from "@tanstack/react-query";

import { authService } from "@/services/auth";
import { saveTokens, clearTokens } from "@/services/api";

import type {
  User,
  Organization,
  LoginRequest,
  RegisterRequest,
} from "@/types/auth";

interface AuthContextType {
  user: User | null;
  organizations: Organization[];
  organization: Organization | null;
  isAuthenticated: boolean;
  isLoading: boolean;

  login: (request: LoginRequest) => Promise<void>;
  register: (request: RegisterRequest) => Promise<void>;
  logout: () => Promise<void>;
  selectOrganization: (id: string) => void;
}

export const AuthContext = createContext<AuthContextType | null>(
  null
);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);

  const [organizations, setOrganizations] = useState<Organization[]>([]);

  const [organization, setOrganization] =
    useState<Organization | null>(null);

  const [isLoading, setIsLoading] = useState(true);

  const queryClient = useQueryClient();

  function resetSession() {
    clearTokens();
    queryClient.clear();

    setUser(null);
    setOrganizations([]);
    setOrganization(null);
  }

  async function loadSession() {
    const [currentUser, organizationList] = await Promise.all([
      authService.getCurrentUser(),
      authService.getOrganizations(),
    ]);

    const savedId = sessionStorage.getItem("organization_id");

    const selected =
      organizationList.find((org) => org.id === savedId) ??
      organizationList[0] ??
      null;

    setUser(currentUser);
    setOrganizations(organizationList);
    setOrganization(selected);

    if (selected) {
      sessionStorage.setItem("organization_id", selected.id);
    }
  }

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        if (sessionStorage.getItem("access_token")) {
          const [currentUser, organizationList] = await Promise.all([
            authService.getCurrentUser(),
            authService.getOrganizations(),
          ]);

          if (!active) return;

          const savedId = sessionStorage.getItem("organization_id");

          const selected =
            organizationList.find((org) => org.id === savedId) ??
            organizationList[0] ??
            null;

          setUser(currentUser);
          setOrganizations(organizationList);
          setOrganization(selected);

          if (selected) {
            sessionStorage.setItem("organization_id", selected.id);
          }
        }
      } catch {
        if (active) {
          clearTokens();
          queryClient.clear();

          setUser(null);
          setOrganizations([]);
          setOrganization(null);
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }

    function handleExpiredSession() {
      clearTokens();
      queryClient.clear();

      setUser(null);
      setOrganizations([]);
      setOrganization(null);
    }

    window.addEventListener(
      "tokenops:session-expired",
      handleExpiredSession
    );

    void initialize();

    return () => {
      active = false;

      window.removeEventListener(
        "tokenops:session-expired",
        handleExpiredSession
      );
    };
  }, [queryClient]);

  async function login(request: LoginRequest) {
    resetSession();

    try {
      const tokens = await authService.login(request);

      saveTokens(tokens);

      await loadSession();
    } catch (error) {
      resetSession();
      throw error;
    }
  }

  async function register(request: RegisterRequest) {
    await authService.register(request);

    await login({
      email: request.email,
      password: request.password,
    });
  }

  async function logout() {
    try {
      await authService.logout();
    } finally {
      resetSession();
    }
  }

  function selectOrganization(id: string) {
    const selected = organizations.find((org) => org.id === id);

    if (!selected) return;

    queryClient.clear();

    setOrganization(selected);

    sessionStorage.setItem("organization_id", selected.id);
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        organizations,
        organization,
        isAuthenticated: !!user,
        isLoading,
        login,
        register,
        logout,
        selectOrganization,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
