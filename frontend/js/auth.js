const CONFIG = {
  REGION: "ap-south-1",
  COGNITO_CLIENT_ID: "1703ucmjmrq46td9fv7ggp6cdd",
  API_BASE_URL: "https://r0hbttwap2.execute-api.ap-south-1.amazonaws.com/dev",
};

const COGNITO_ENDPOINT = `https://cognito-idp.${CONFIG.REGION}.amazonaws.com/`;

async function cognitoRequest(target, payload) {
  const res = await fetch(COGNITO_ENDPOINT, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-amz-json-1.1",
      "X-Amz-Target": `AWSCognitoIdentityProviderService.${target}`,
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || "Authentication error");
  return data;
}

const Auth = {
  getIdToken: () => localStorage.getItem("id_token"),
  getEmail: () => localStorage.getItem("user_email"),
  isLoggedIn: () => Boolean(localStorage.getItem("id_token")),

  async signUp(email, password) {
    return cognitoRequest("SignUp", {
      ClientId: CONFIG.COGNITO_CLIENT_ID,
      Username: email,
      Password: password,
      UserAttributes: [{ Name: "email", Value: email }],
    });
  },

  async confirmSignUp(email, code) {
    return cognitoRequest("ConfirmSignUp", {
      ClientId: CONFIG.COGNITO_CLIENT_ID,
      Username: email,
      ConfirmationCode: code,
    });
  },

  async login(email, password) {
    const data = await cognitoRequest("InitiateAuth", {
      AuthFlow: "USER_PASSWORD_AUTH",
      ClientId: CONFIG.COGNITO_CLIENT_ID,
      AuthParameters: { USERNAME: email, PASSWORD: password },
    });
    const token = data.AuthenticationResult.IdToken;
    localStorage.setItem("id_token", token);
    localStorage.setItem("user_email", email);
    return token;
  },

  logout() {
    localStorage.removeItem("id_token");
    localStorage.removeItem("user_email");
  },
};