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
  ApplicationForm,
  ApplicationPatch,
  ApplicationSummary,
  ConflictResponse,
  ForbiddenResponse,
  NotFoundResponse,
  StatusTransition,
  ValidationErrorResponse,
  VersionedCommand
} from '../../model';

import { apiRequest } from '../../../http';
import type { ErrorType , BodyType } from '../../../http';

// https://stackoverflow.com/questions/49579094/typescript-conditional-types-filter-out-readonly-properties-pick-only-requir/49579497#49579497
type IfEquals<X, Y, A = X, B = never> = (<T>() => T extends X ? 1 : 2) extends <
T,
>() => T extends Y ? 1 : 2
? A
: B;

type WritableKeys<T> = {
[P in keyof T]-?: IfEquals<
  { [Q in P]: T[P] },
  { -readonly [Q in P]: T[P] },
  P
>;
}[keyof T];

type UnionToIntersection<U> =
  (U extends any ? (k: U)=>void : never) extends ((k: infer I)=>void) ? I : never;
type DistributeReadOnlyOverUnions<T> = T extends any ? NonReadonly<T> : never;

type Writable<T> = Pick<T, WritableKeys<T>>;
type NonReadonly<T> = [T] extends [UnionToIntersection<T>] ? {
  [P in keyof Writable<T>]: T[P] extends object
    ? NonReadonly<NonNullable<T[P]>>
    : T[P];
} : DistributeReadOnlyOverUnions<T>;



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
 * @summary Заявки организации текущего клиента
 */
export const listMyApplications = (

 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<ApplicationSummary[]>(
      {url: `/applications`, method: 'GET', signal
    },
      options);
    }




export const getListMyApplicationsQueryKey = () => {
    return [
    `/applications`
    ] as const;
    }


export const getListMyApplicationsQueryOptions = <TData = Awaited<ReturnType<typeof listMyApplications>>, TError = ErrorType<unknown>>( options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getListMyApplicationsQueryKey();



    const queryFn: QueryFunction<Awaited<ReturnType<typeof listMyApplications>>> = ({ signal }) => listMyApplications(requestOptions, signal);





   return  { queryKey, queryFn, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type ListMyApplicationsQueryResult = NonNullable<Awaited<ReturnType<typeof listMyApplications>>>
export type ListMyApplicationsQueryError = ErrorType<unknown>


export function useListMyApplications<TData = Awaited<ReturnType<typeof listMyApplications>>, TError = ErrorType<unknown>>(
  options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof listMyApplications>>,
          TError,
          Awaited<ReturnType<typeof listMyApplications>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListMyApplications<TData = Awaited<ReturnType<typeof listMyApplications>>, TError = ErrorType<unknown>>(
  options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof listMyApplications>>,
          TError,
          Awaited<ReturnType<typeof listMyApplications>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListMyApplications<TData = Awaited<ReturnType<typeof listMyApplications>>, TError = ErrorType<unknown>>(
  options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Заявки организации текущего клиента
 */

export function useListMyApplications<TData = Awaited<ReturnType<typeof listMyApplications>>, TError = ErrorType<unknown>>(
  options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listMyApplications>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getListMyApplicationsQueryOptions(options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Организация берётся из профиля клиента. Все поля анкеты необязательны — черновик дозаполняется PATCH.
 * @summary Создать черновик заявки
 */
export const createApplication = (
    applicationForm: BodyType<NonReadonly<ApplicationForm>>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: applicationForm, signal
    },
      options);
    }




export const getCreateApplicationMutationKey = () => ['createApplication'] as const;

export const getCreateApplicationMutationOptions = <TError = ErrorType<ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof createApplication>>, TError,CreateApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof createApplication>>, TError,CreateApplicationMutationVariables, TContext> => {

const mutationKey = getCreateApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof createApplication>>, CreateApplicationMutationVariables> = (props) => {
          const {data} = props ?? {};

          return  createApplication(data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type CreateApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof createApplication>>>
    export type CreateApplicationMutationBody = BodyType<NonReadonly<ApplicationForm>>
    export type CreateApplicationMutationError = ErrorType<ValidationErrorResponse>
    export type CreateApplicationMutationVariables = {data: BodyType<NonReadonly<ApplicationForm>>}

    /**
 * @summary Создать черновик заявки
 */
export const useCreateApplication = <TError = ErrorType<ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof createApplication>>, TError,CreateApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof createApplication>>,
        TError,
        CreateApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getCreateApplicationMutationOptions(options), queryClient);
    }
    /**
 * @summary Заявка со статусом, контекстом статуса и решением
 */
export const getApplication = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}`, method: 'GET', signal
    },
      options);
    }




export const getGetApplicationQueryKey = (id: string,) => {
    return [
    `/applications/${id}`
    ] as const;
    }


export const getGetApplicationQueryOptions = <TData = Awaited<ReturnType<typeof getApplication>>, TError = ErrorType<NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getGetApplicationQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof getApplication>>> = ({ signal }) => getApplication(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type GetApplicationQueryResult = NonNullable<Awaited<ReturnType<typeof getApplication>>>
export type GetApplicationQueryError = ErrorType<NotFoundResponse>


export function useGetApplication<TData = Awaited<ReturnType<typeof getApplication>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof getApplication>>,
          TError,
          Awaited<ReturnType<typeof getApplication>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetApplication<TData = Awaited<ReturnType<typeof getApplication>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof getApplication>>,
          TError,
          Awaited<ReturnType<typeof getApplication>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetApplication<TData = Awaited<ReturnType<typeof getApplication>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Заявка со статусом, контекстом статуса и решением
 */

export function useGetApplication<TData = Awaited<ReturnType<typeof getApplication>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplication>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getGetApplicationQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Только в статусе DRAFT. Передаются изменённые поля и `version`.
 * @summary Автосохранение черновика
 */
export const updateApplication = (
    id: string,
    applicationPatch: BodyType<NonReadonly<ApplicationPatch>>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}`, method: 'PATCH',
      headers: {'Content-Type': 'application/json', },
      data: applicationPatch, signal
    },
      options);
    }




export const getUpdateApplicationMutationKey = () => ['updateApplication'] as const;

export const getUpdateApplicationMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof updateApplication>>, TError,UpdateApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof updateApplication>>, TError,UpdateApplicationMutationVariables, TContext> => {

const mutationKey = getUpdateApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof updateApplication>>, UpdateApplicationMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  updateApplication(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type UpdateApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof updateApplication>>>
    export type UpdateApplicationMutationBody = BodyType<NonReadonly<ApplicationPatch>>
    export type UpdateApplicationMutationError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>
    export type UpdateApplicationMutationVariables = {id: string;data: BodyType<NonReadonly<ApplicationPatch>>}

    /**
 * @summary Автосохранение черновика
 */
export const useUpdateApplication = <TError = ErrorType<NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof updateApplication>>, TError,UpdateApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof updateApplication>>,
        TError,
        UpdateApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getUpdateApplicationMutationOptions(options), queryClient);
    }
    /**
 * DRAFT → SUBMITTED и запуск конвейера. Проверяются полнота анкеты, лимиты продукта, ИНН/ОГРН и согласие
 * на запрос КИ; ошибки — 422 со списком полей, заявка остаётся черновиком.
 * @summary Подать заявку
 */
export const submitApplication = (
    id: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/submit`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getSubmitApplicationMutationKey = () => ['submitApplication'] as const;

export const getSubmitApplicationMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof submitApplication>>, TError,SubmitApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof submitApplication>>, TError,SubmitApplicationMutationVariables, TContext> => {

const mutationKey = getSubmitApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof submitApplication>>, SubmitApplicationMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  submitApplication(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type SubmitApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof submitApplication>>>
    export type SubmitApplicationMutationBody = BodyType<VersionedCommand>
    export type SubmitApplicationMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>
    export type SubmitApplicationMutationVariables = {id: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Подать заявку
 */
export const useSubmitApplication = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse | ValidationErrorResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof submitApplication>>, TError,SubmitApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof submitApplication>>,
        TError,
        SubmitApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getSubmitApplicationMutationOptions(options), queryClient);
    }
    /**
 * Из DRAFT и INFO_REQUESTED → CANCELLED.
 * @summary Отменить заявку
 */
export const cancelApplication = (
    id: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/cancel`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getCancelApplicationMutationKey = () => ['cancelApplication'] as const;

export const getCancelApplicationMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof cancelApplication>>, TError,CancelApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof cancelApplication>>, TError,CancelApplicationMutationVariables, TContext> => {

const mutationKey = getCancelApplicationMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof cancelApplication>>, CancelApplicationMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  cancelApplication(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type CancelApplicationMutationResult = NonNullable<Awaited<ReturnType<typeof cancelApplication>>>
    export type CancelApplicationMutationBody = BodyType<VersionedCommand>
    export type CancelApplicationMutationError = ErrorType<NotFoundResponse | ConflictResponse>
    export type CancelApplicationMutationVariables = {id: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Отменить заявку
 */
export const useCancelApplication = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof cancelApplication>>, TError,CancelApplicationMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof cancelApplication>>,
        TError,
        CancelApplicationMutationVariables,
        TContext
      > => {
      return useMutation(getCancelApplicationMutationOptions(options), queryClient);
    }
    /**
 * Полная история переходов из StatusHistory, старые сверху.
 * @summary История статусов
 */
export const getApplicationHistory = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<StatusTransition[]>(
      {url: `/applications/${id}/history`, method: 'GET', signal
    },
      options);
    }




export const getGetApplicationHistoryQueryKey = (id: string,) => {
    return [
    `/applications/${id}/history`
    ] as const;
    }


export const getGetApplicationHistoryQueryOptions = <TData = Awaited<ReturnType<typeof getApplicationHistory>>, TError = ErrorType<NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getGetApplicationHistoryQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof getApplicationHistory>>> = ({ signal }) => getApplicationHistory(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type GetApplicationHistoryQueryResult = NonNullable<Awaited<ReturnType<typeof getApplicationHistory>>>
export type GetApplicationHistoryQueryError = ErrorType<NotFoundResponse>


export function useGetApplicationHistory<TData = Awaited<ReturnType<typeof getApplicationHistory>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof getApplicationHistory>>,
          TError,
          Awaited<ReturnType<typeof getApplicationHistory>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetApplicationHistory<TData = Awaited<ReturnType<typeof getApplicationHistory>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof getApplicationHistory>>,
          TError,
          Awaited<ReturnType<typeof getApplicationHistory>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetApplicationHistory<TData = Awaited<ReturnType<typeof getApplicationHistory>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary История статусов
 */

export function useGetApplicationHistory<TData = Awaited<ReturnType<typeof getApplicationHistory>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getApplicationHistory>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getGetApplicationHistoryQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






