/**
 * Сгенерировано orval из backend/openapi.yaml. Не править: npm run api
 */
import {
  useMutation,
  useQuery
} from '@tanstack/react-query';
import type {
  DataTag,
  DefinedInitialDataOptions,
  DefinedUseQueryResult,
  MutationFunction,
  QueryClient,
  QueryFunction,
  QueryKey,
  UndefinedInitialDataOptions,
  UseMutationOptions,
  UseMutationResult,
  UseQueryOptions,
  UseQueryResult
} from '@tanstack/react-query';

import type {
  Application,
  ConflictResponse,
  InfoRequest,
  InfoRequestResponse,
  NotFoundResponse,
  ValidationErrorResponse
} from '../../model';

import { apiRequest } from '../../../http';
import type { ErrorType , BodyType } from '../../../http';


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
 * @summary Дозапросы по заявке
 */
export const listInfoRequests = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<InfoRequest[]>(
      {url: `/applications/${id}/info-requests`, method: 'GET', signal
    },
      options);
    }




export const getListInfoRequestsQueryKey = (id: string,) => {
    return [
    `/applications/${id}/info-requests`
    ] as const;
    }


export const getListInfoRequestsQueryOptions = <TData = Awaited<ReturnType<typeof listInfoRequests>>, TError = ErrorType<NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getListInfoRequestsQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof listInfoRequests>>> = ({ signal }) => listInfoRequests(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type ListInfoRequestsQueryResult = NonNullable<Awaited<ReturnType<typeof listInfoRequests>>>
export type ListInfoRequestsQueryError = ErrorType<NotFoundResponse>


export function useListInfoRequests<TData = Awaited<ReturnType<typeof listInfoRequests>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof listInfoRequests>>,
          TError,
          Awaited<ReturnType<typeof listInfoRequests>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListInfoRequests<TData = Awaited<ReturnType<typeof listInfoRequests>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof listInfoRequests>>,
          TError,
          Awaited<ReturnType<typeof listInfoRequests>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListInfoRequests<TData = Awaited<ReturnType<typeof listInfoRequests>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Дозапросы по заявке
 */

export function useListInfoRequests<TData = Awaited<ReturnType<typeof listInfoRequests>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listInfoRequests>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getListInfoRequestsQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Текст и/или ранее загруженные документы. Когда закрыт последний открытый дозапрос,
 * заявка уходит INFO_REQUESTED → VALIDATING (или обратно к андеррайтеру, если дозапрос был ручным).
 * @summary Ответить на дозапрос
 */
export const respondInfoRequest = (
    id: string,
    requestId: string,
    infoRequestResponse: BodyType<InfoRequestResponse>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/info-requests/${requestId}/response`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: infoRequestResponse, signal
    },
      options);
    }




export const getRespondInfoRequestMutationKey = () => ['respondInfoRequest'] as const;

export const getRespondInfoRequestMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof respondInfoRequest>>, TError,RespondInfoRequestMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof respondInfoRequest>>, TError,RespondInfoRequestMutationVariables, TContext> => {

const mutationKey = getRespondInfoRequestMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof respondInfoRequest>>, RespondInfoRequestMutationVariables> = (props) => {
          const {id,requestId,data} = props ?? {};

          return  respondInfoRequest(id,requestId,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type RespondInfoRequestMutationResult = NonNullable<Awaited<ReturnType<typeof respondInfoRequest>>>
    export type RespondInfoRequestMutationBody = BodyType<InfoRequestResponse>
    export type RespondInfoRequestMutationError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>
    export type RespondInfoRequestMutationVariables = {id: string;requestId: string;data: BodyType<InfoRequestResponse>}

    /**
 * @summary Ответить на дозапрос
 */
export const useRespondInfoRequest = <TError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof respondInfoRequest>>, TError,RespondInfoRequestMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof respondInfoRequest>>,
        TError,
        RespondInfoRequestMutationVariables,
        TContext
      > => {
      return useMutation(getRespondInfoRequestMutationOptions(options), queryClient);
    }
