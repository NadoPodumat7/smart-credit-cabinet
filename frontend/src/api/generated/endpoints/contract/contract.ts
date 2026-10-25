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
  Contract,
  NotFoundResponse,
  Problem,
  SignRequest,
  SigningCode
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
 * @summary Договор, условия и график платежей
 */
export const getContract = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Contract>(
      {url: `/applications/${id}/contract`, method: 'GET', signal
    },
      options);
    }




export const getGetContractQueryKey = (id: string,) => {
    return [
    `/applications/${id}/contract`
    ] as const;
    }


export const getGetContractQueryOptions = <TData = Awaited<ReturnType<typeof getContract>>, TError = ErrorType<NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getGetContractQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof getContract>>> = ({ signal }) => getContract(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type GetContractQueryResult = NonNullable<Awaited<ReturnType<typeof getContract>>>
export type GetContractQueryError = ErrorType<NotFoundResponse>


export function useGetContract<TData = Awaited<ReturnType<typeof getContract>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof getContract>>,
          TError,
          Awaited<ReturnType<typeof getContract>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetContract<TData = Awaited<ReturnType<typeof getContract>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof getContract>>,
          TError,
          Awaited<ReturnType<typeof getContract>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useGetContract<TData = Awaited<ReturnType<typeof getContract>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Договор, условия и график платежей
 */

export function useGetContract<TData = Awaited<ReturnType<typeof getContract>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof getContract>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getGetContractQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * Симуляция SMS: код возвращается в ответе и показывается на экране (ТЗ запрещает SMS в сценарии).
 * В БД хранится только хэш кода. Новый вызов отменяет предыдущий код.
 * @summary Выпустить код подписания
 */
export const issueSigningCode = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<SigningCode>(
      {url: `/applications/${id}/contract/code`, method: 'POST', signal
    },
      options);
    }




export const getIssueSigningCodeMutationKey = () => ['issueSigningCode'] as const;

export const getIssueSigningCodeMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof issueSigningCode>>, TError,IssueSigningCodeMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof issueSigningCode>>, TError,IssueSigningCodeMutationVariables, TContext> => {

const mutationKey = getIssueSigningCodeMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof issueSigningCode>>, IssueSigningCodeMutationVariables> = (props) => {
          const {id} = props ?? {};

          return  issueSigningCode(id,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type IssueSigningCodeMutationResult = NonNullable<Awaited<ReturnType<typeof issueSigningCode>>>

    export type IssueSigningCodeMutationError = ErrorType<NotFoundResponse | ConflictResponse>
    export type IssueSigningCodeMutationVariables = {id: string}

    /**
 * @summary Выпустить код подписания
 */
export const useIssueSigningCode = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof issueSigningCode>>, TError,IssueSigningCodeMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof issueSigningCode>>,
        TError,
        IssueSigningCodeMutationVariables,
        TContext
      > => {
      return useMutation(getIssueSigningCodeMutationOptions(options), queryClient);
    }
    /**
 * SIGNING → SIGNED, затем выдача через мок АБС (DISBURSING → DISBURSED, при сбое — повтор воркером).
 * @summary Подписать договор кодом
 */
export const signContract = (
    id: string,
    signRequest: BodyType<SignRequest>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/contract/sign`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: signRequest, signal
    },
      options);
    }




export const getSignContractMutationKey = () => ['signContract'] as const;

export const getSignContractMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse | Problem>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof signContract>>, TError,SignContractMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof signContract>>, TError,SignContractMutationVariables, TContext> => {

const mutationKey = getSignContractMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof signContract>>, SignContractMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  signContract(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type SignContractMutationResult = NonNullable<Awaited<ReturnType<typeof signContract>>>
    export type SignContractMutationBody = BodyType<SignRequest>
    export type SignContractMutationError = ErrorType<NotFoundResponse | ConflictResponse | Problem>
    export type SignContractMutationVariables = {id: string;data: BodyType<SignRequest>}

    /**
 * @summary Подписать договор кодом
 */
export const useSignContract = <TError = ErrorType<NotFoundResponse | ConflictResponse | Problem>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof signContract>>, TError,SignContractMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof signContract>>,
        TError,
        SignContractMutationVariables,
        TContext
      > => {
      return useMutation(getSignContractMutationOptions(options), queryClient);
    }
