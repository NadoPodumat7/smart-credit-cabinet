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
  ConflictResponse,
  Dossier,
  ForbiddenResponse,
  GetQueueParams,
  InfoRequest,
  InfoRequestCreate,
  ManualDecisionRequest,
  NotFoundResponse,
  QueuePage,
  ValidationErrorResponse,
  VersionedCommand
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
 * @summary Очередь заявок сотрудника
 */
export const getQueue = (
    params?: GetQueueParams,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<QueuePage>(
      {url: `/bank/queue`, method: 'GET',
        params, signal
    },
      options);
    }




export const getGetQueueQueryKey = (params?: GetQueueParams,) => {
    return [
    `/bank/queue`, ...(params ? [params] : [])
    ] as const;
    }


export const getGetQueueQueryOptions = <TData = Awaited<ReturnType<typeof getQueue>>, TError = ErrorType<ForbiddenResponse>>(params?: GetQueueParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getGetQueueQueryKey(params);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof getQueue>>> = ({ signal }) => getQueue(params, requestOptions, signal);





   return  { queryKey, queryFn, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type GetQueueQueryResult = NonNullable<Awaited<ReturnType<typeof getQueue>>>
export type GetQueueQueryError = ErrorType<ForbiddenResponse>


export function useGetQueue<TData = Awaited<ReturnType<typeof getQueue>>, TError = ErrorType<ForbiddenResponse>>(
 params: undefined |  GetQueueParams, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof getQueue>>,
          TError,
          Awaited<ReturnType<typeof getQueue>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetQueue<TData = Awaited<ReturnType<typeof getQueue>>, TError = ErrorType<ForbiddenResponse>>(
 params?: GetQueueParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof getQueue>>,
          TError,
          Awaited<ReturnType<typeof getQueue>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetQueue<TData = Awaited<ReturnType<typeof getQueue>>, TError = ErrorType<ForbiddenResponse>>(
 params?: GetQueueParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Очередь заявок сотрудника
 */

export function useGetQueue<TData = Awaited<ReturnType<typeof getQueue>>, TError = ErrorType<ForbiddenResponse>>(
 params?: GetQueueParams, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getQueue>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getGetQueueQueryOptions(params,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Анкета, организация, ответы источников, скоринг, рекомендация движка, решения, дозапросы, документы, история.
 * @summary Досье заявки одним ответом
 */
export const getDossier = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Dossier>(
      {url: `/bank/applications/${id}`, method: 'GET', signal
    },
      options);
    }




export const getGetDossierQueryKey = (id: string,) => {
    return [
    `/bank/applications/${id}`
    ] as const;
    }


export const getGetDossierQueryOptions = <TData = Awaited<ReturnType<typeof getDossier>>, TError = ErrorType<ForbiddenResponse | NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getGetDossierQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof getDossier>>> = ({ signal }) => getDossier(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type GetDossierQueryResult = NonNullable<Awaited<ReturnType<typeof getDossier>>>
export type GetDossierQueryError = ErrorType<ForbiddenResponse | NotFoundResponse>


export function useGetDossier<TData = Awaited<ReturnType<typeof getDossier>>, TError = ErrorType<ForbiddenResponse | NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof getDossier>>,
          TError,
          Awaited<ReturnType<typeof getDossier>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetDossier<TData = Awaited<ReturnType<typeof getDossier>>, TError = ErrorType<ForbiddenResponse | NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof getDossier>>,
          TError,
          Awaited<ReturnType<typeof getDossier>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetDossier<TData = Awaited<ReturnType<typeof getDossier>>, TError = ErrorType<ForbiddenResponse | NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Досье заявки одним ответом
 */

export function useGetDossier<TData = Awaited<ReturnType<typeof getDossier>>, TError = ErrorType<ForbiddenResponse | NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getDossier>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getGetDossierQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Закрепляет заявку за текущим андеррайтером. Уже закреплена за другим → 409 ALREADY_ASSIGNED.
 * @summary Взять заявку в работу
 */
export const assignApplication = (
    id: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Dossier>(
      {url: `/bank/applications/${id}/assign`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getAssignApplicationMutationKey = () => ['assignApplication'] as const;

export const getAssignApplicationMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof assignApplication>>, TError,AssignApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof assignApplication>>, TError,AssignApplicationMutationVariables, TContext> => {

const mutationKey = getAssignApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof assignApplication>>, AssignApplicationMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  assignApplication(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type AssignApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof assignApplication>>>
    export type AssignApplicationMutationBody = BodyType<VersionedCommand>
    export type AssignApplicationMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>
    export type AssignApplicationMutationVariables = {id: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Взять заявку в работу
 */
export const useAssignApplication = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof assignApplication>>, TError,AssignApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof assignApplication>>,
        TError,
        AssignApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getAssignApplicationMutationOptions(options), queryClient);
    }
    /**
 * @summary Вернуть заявку в общую очередь
 */
export const releaseApplication = (
    id: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Dossier>(
      {url: `/bank/applications/${id}/release`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getReleaseApplicationMutationKey = () => ['releaseApplication'] as const;

export const getReleaseApplicationMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof releaseApplication>>, TError,ReleaseApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof releaseApplication>>, TError,ReleaseApplicationMutationVariables, TContext> => {

const mutationKey = getReleaseApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof releaseApplication>>, ReleaseApplicationMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  releaseApplication(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type ReleaseApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof releaseApplication>>>
    export type ReleaseApplicationMutationBody = BodyType<VersionedCommand>
    export type ReleaseApplicationMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>
    export type ReleaseApplicationMutationVariables = {id: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Вернуть заявку в общую очередь
 */
export const useReleaseApplication = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof releaseApplication>>, TError,ReleaseApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof releaseApplication>>,
        TError,
        ReleaseApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getReleaseApplicationMutationOptions(options), queryClient);
    }
    /**
 * Из MANUAL_REVIEW. Только андеррайтер, за которым закреплена заявка. Комментарий обязателен.
 * APPROVED и COUNTER_OFFER требуют `offers`; INFO_REQUESTED — `info_request`.
 * Решение пишется в Decision с `decided_by = MANUAL`, автором и комментарием.
 * @summary Ручное решение андеррайтера
 */
export const decideManually = (
    id: string,
    manualDecisionRequest: BodyType<ManualDecisionRequest>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Dossier>(
      {url: `/bank/applications/${id}/decision`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: manualDecisionRequest, signal
    },
      options);
    }




export const getDecideManuallyMutationKey = () => ['decideManually'] as const;

export const getDecideManuallyMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof decideManually>>, TError,DecideManuallyMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof decideManually>>, TError,DecideManuallyMutationVariables, TContext> => {

const mutationKey = getDecideManuallyMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof decideManually>>, DecideManuallyMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  decideManually(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type DecideManuallyMutationResult = NonNullable<Awaited<ReturnType<typeof decideManually>>>
    export type DecideManuallyMutationBody = BodyType<ManualDecisionRequest>
    export type DecideManuallyMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>
    export type DecideManuallyMutationVariables = {id: string;data: BodyType<ManualDecisionRequest>}

    /**
 * @summary Ручное решение андеррайтера
 */
export const useDecideManually = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof decideManually>>, TError,DecideManuallyMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof decideManually>>,
        TError,
        DecideManuallyMutationVariables,
        TContext
      > => {
      return useMutation(getDecideManuallyMutationOptions(options), queryClient);
    }
    /**
 * MANUAL_REVIEW → INFO_REQUESTED. Ответ клиента вернёт заявку в MANUAL_REVIEW.
 * @summary Дозапрос от андеррайтера
 */
export const createInfoRequest = (
    id: string,
    versionedCommandInfoRequestCreate: BodyType<VersionedCommand & InfoRequestCreate>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<InfoRequest>(
      {url: `/bank/applications/${id}/info-requests`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommandInfoRequestCreate, signal
    },
      options);
    }




export const getCreateInfoRequestMutationKey = () => ['createInfoRequest'] as const;

export const getCreateInfoRequestMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof createInfoRequest>>, TError,CreateInfoRequestMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof createInfoRequest>>, TError,CreateInfoRequestMutationVariables, TContext> => {

const mutationKey = getCreateInfoRequestMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof createInfoRequest>>, CreateInfoRequestMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  createInfoRequest(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type CreateInfoRequestMutationResult = NonNullable<Awaited<ReturnType<typeof createInfoRequest>>>
    export type CreateInfoRequestMutationBody = BodyType<VersionedCommand & InfoRequestCreate>
    export type CreateInfoRequestMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>
    export type CreateInfoRequestMutationVariables = {id: string;data: BodyType<VersionedCommand & InfoRequestCreate>}

    /**
 * @summary Дозапрос от андеррайтера
 */
export const useCreateInfoRequest = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof createInfoRequest>>, TError,CreateInfoRequestMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof createInfoRequest>>,
        TError,
        CreateInfoRequestMutationVariables,
        TContext
      > => {
      return useMutation(getCreateInfoRequestMutationOptions(options), queryClient);
    }
