import { AuthenticationDetails, CognitoUser, CognitoUserPool, CognitoUserSession } from "amazon-cognito-identity-js";

const pool = () =>
  new CognitoUserPool({
    UserPoolId: process.env.NEXT_PUBLIC_USER_POOL_ID ?? "",
    ClientId: process.env.NEXT_PUBLIC_USER_POOL_CLIENT_ID ?? "",
  });

export type SignInResult = { status: "ok"; token: string } | { status: "new-password"; user: CognitoUser };

/** Sign in with Cognito (SRP, so the password is never sent in plain form). */
export function signIn(email: string, password: string): Promise<SignInResult> {
  const user = new CognitoUser({ Username: email, Pool: pool() });
  return new Promise((resolve, reject) => {
    user.authenticateUser(new AuthenticationDetails({ Username: email, Password: password }), {
      onSuccess: (s) => resolve({ status: "ok", token: s.getIdToken().getJwtToken() }),
      onFailure: reject,
      newPasswordRequired: () => resolve({ status: "new-password", user }), // first sign-in after admin creates the user
    });
  });
}

export function setNewPassword(user: CognitoUser, password: string): Promise<string> {
  return new Promise((resolve, reject) => {
    user.completeNewPasswordChallenge(password, {}, {
      onSuccess: (s) => resolve(s.getIdToken().getJwtToken()),
      onFailure: reject,
    });
  });
}

/** Returns a valid token for a user who is already signed in, or null. */
export function currentToken(): Promise<string | null> {
  const user = pool().getCurrentUser();
  if (!user) return Promise.resolve(null);
  return new Promise((resolve) => {
    user.getSession((err: Error | null, s: CognitoUserSession | null) =>
      resolve(!err && s?.isValid() ? s.getIdToken().getJwtToken() : null),
    );
  });
}

export function signOut(): void {
  pool().getCurrentUser()?.signOut();
}
