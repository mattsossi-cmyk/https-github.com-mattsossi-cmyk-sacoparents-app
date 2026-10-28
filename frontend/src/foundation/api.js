// SA CoParents - calls to the Foundation Statement and Co-Parenting Agreement API.
// Sends the login the same way as the rest of the app: the shared axios client with the sign-in cookie.
import { api } from '../lib/api';

async function request(path, { method = 'GET', body } = {}) {
  try {
    const res = await api.request({ url: path, method, data: body });
    return res.data;
  } catch (e) {
    const detail = e && e.response && e.response.data && e.response.data.detail;
    const err = new Error((typeof detail === 'string' && detail) || 'Something went wrong. Please try again.');
    err.status = e && e.response ? e.response.status : 0;
    throw err;
  }
}

export const getStatement = () => request('/foundation-statement');
export const saveStatement = (data) => request('/foundation-statement', { method: 'PUT', body: { data } });
export const getSharePreview = () => request('/foundation-statement/share-preview');
export const shareStatement = () => request('/foundation-statement/share', { method: 'POST' });

export const getAgreement = () => request('/coparenting-agreement');
export const getSignedAgreement = () => request('/coparenting-agreement/signed');
export const sendAgreementAction = (change) =>
  request('/coparenting-agreement/actions', { method: 'POST', body: change });
export const withdrawAgreement = () => request('/coparenting-agreement', { method: 'DELETE' });
export const getReadiness = () => request('/coparenting-agreement/readiness');

export const getStatementAlign = () => request('/foundation-statement/align');
export const sendStatementAlign = () => request('/foundation-statement/align', { method: 'POST' });

// Downloads a PDF the server builds for this parent (their own statement, or the final approved agreement).
export async function downloadFile(path, filename) {
  let res;
  try {
    res = await api.get(path, { responseType: 'blob' });
  } catch (e) {
    let detail = '';
    try {
      detail = JSON.parse(await e.response.data.text()).detail;
    } catch (ignored) {
      detail = '';
    }
    throw new Error((typeof detail === 'string' && detail) || "Couldn't download it. Please try again.");
  }
  const url = URL.createObjectURL(res.data);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export const getPreviewSubmit = () => request('/preview-submit/me');
export const sendPreviewSubmit = () => request('/preview-submit/me', { method: 'POST' });
