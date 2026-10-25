/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import {
  useQuery
} from '@tanstack/react-query';
import type {
  DataTag,
  DefinedInitialDataOptions,
  DefinedUseQueryResult,
  QueryClient,
  QueryFunction,
  QueryKey,
  UndefinedInitialDataOptions,
  UseQueryOptions,
  UseQueryResult
} from '@tanstack/react-query';

import type {
  NotFoundResponse,
  StreamApplicationEventsParams
} from '../../model';

import { apiRequest } from '../../../http';
import type { ErrorType } from '../../../http';


type SecondParameter<T extends (...args: never) => unknown> = Parameters<T>[1];



const withQueryKey = <T extends object, K>(query: T, queryKey: K): T & { queryKey: K } => {
  const result = { queryKey } as T & { queryKey: K };
  for (const key of Object.keys(query)) {
    // The explicit queryKey always wins, matching the previous
    // `{ ...query, queryKey }` spread where it was set last.
    if (key === 'queryKey') continue;
    Object.defineProperty(result, key, {
      enumerable: true,
      configurable: true,
      get: () => (query as Record<string, unknown>)[key],
    });
  }
  return result;
};

/**
 * `text/event-stream`, событие `application.status_changed`. `id` события — id записи истории,
 * браузер сам присылает его в `Last-Event-ID` при переподключении. Соединение живёт до 5 минут,
 * затем EventSource переподключается. Запасной вариант — опрос `GET /applications/{id}`.
 * @summary Поток событий заявки (SSE)
 */
export const streamApplicationEvents = (
    id: string,
    params?: StreamApplicationEventsParams,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<string>(
      {url: `/applications/${id}/events`, method: 'GET',
        params, signal
    },
      options);
    }




export const getStreamApplicationEventsQueryKey = (id: string,
    params?: StreamApplicationEventsParams,) => {
    return [
    `/applications/${id}/events`, ...(params ? [params] : [])
    ] as const;
    }


export const getStreamApplicationEventsQueryOptions = <TData = Awaited<ReturnType<typeof streamApplicationEvents>>, TError = ErrorType<NotFoundResponse>>(id: string,
    params?: StreamApplicationEventsParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getStreamApplicationEventsQueryKey(id,params);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof streamApplicationEvents>>> = ({ signal }) => streamApplicationEvents(id,params, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type StreamApplicationEventsQueryResult = NonNullable<Awaited<ReturnType<typeof streamApplicationEvents>>>
export type StreamApplicationEventsQueryError = ErrorType<NotFoundResponse>


export function useStreamApplicationEvents<TData = Awaited<ReturnType<typeof streamApplicationEvents>>, TError = ErrorType<NotFoundResponse>>(
 id: string,
    params: undefined |  StreamApplicationEventsParams, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof streamApplicationEvents>>,
          TError,
          Awaited<ReturnType<typeof streamApplicationEvents>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useStreamApplicationEvents<TData = Awaited<ReturnType<typeof streamApplicationEvents>>, TError = ErrorType<NotFoundResponse>>(
 id: string,
    params?: StreamApplicationEventsParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof streamApplicationEvents>>,
          TError,
          Awaited<ReturnType<typeof streamApplicationEvents>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useStreamApplicationEvents<TData = Awaited<ReturnType<typeof streamApplicationEvents>>, TError = ErrorType<NotFoundResponse>>(
 id: string,
    params?: StreamApplicationEventsParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Поток событий заявки (SSE)
 */

export function useStreamApplicationEvents<TData = Awaited<ReturnType<typeof streamApplicationEvents>>, TError = ErrorType<NotFoundResponse>>(
 id: string,
    params?: StreamApplicationEventsParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof streamApplicationEvents>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getStreamApplicationEventsQueryOptions(id,params,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






