// Type that maps to the `metadata` returned from the FastAPI Session Endpoint.
export type SessionData = {
  isAuthenticated: boolean;
  tenantName: string;
  identityProviderName: string;
  customField: string;
  tenantCustomDomain?: string;
};
