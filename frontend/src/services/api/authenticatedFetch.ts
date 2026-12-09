export async function authenticatedFetch(
  accessToken: string,
  refreshAccessToken: () => Promise<string | null>,
  request: (token: string) => Promise<Response>,
): Promise<Response> {
  const response = await request(accessToken);

  if (response.status !== 401) {
    return response;
  }

  const refreshedToken = await refreshAccessToken();
  if (refreshedToken === null) {
    return response;
  }

  return request(refreshedToken);
}
