import apiClient from './client';

// O frontend nunca fala com a Anthropic: a chave fica no Django, que faz a
// chamada e devolve so o texto da resposta e os produtos que a busca achou.
export async function askAssistant(messages) {
  const { data } = await apiClient.post('/assistant/chat/', { messages });
  return data;
}
