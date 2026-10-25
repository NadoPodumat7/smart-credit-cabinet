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
  ForbiddenResponse,
  NotFoundResponse,
  Offer,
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
 * При APPROVED — одно предложение, при COUNTER_OFFER — 2–3 варианта для сравнения.
 * @summary Предложения банка
 */
export const listOffers = (
    id: string,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Offer[]>(
      {url: `/applications/${id}/offers`, method: 'GET', signal
    },
      options);
    }




export const getListOffersQueryKey = (id: string,) => {
    return [
    `/applications/${id}/offers`
    ] as const;
    }


export const getListOffersQueryOptions = <TData = Awaited<ReturnType<typeof listOffers>>, TError = ErrorType<NotFoundResponse>>(id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
) => {

const {query: queryOptions, request: requestOptions} = options ?? {};

  const queryKey =  queryOptions?.queryKey ?? getListOffersQueryKey(id);



    const queryFn: QueryFunction<Awaited<ReturnType<typeof listOffers>>> = ({ signal }) => listOffers(id, requestOptions, signal);





   return  { queryKey, queryFn, enabled: id !== null && id !== undefined, ...queryOptions} as UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData> & { queryKey: DataTag<QueryKey, TData, TError> }
}

export type ListOffersQueryResult = NonNullable<Awaited<ReturnType<typeof listOffers>>>
export type ListOffersQueryError = ErrorType<NotFoundResponse>


export function useListOffers<TData = Awaited<ReturnType<typeof listOffers>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options: { query:Partial<UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData>> & Pick<
        DefinedInitialDataOptions<
          Awaited<ReturnType<typeof listOffers>>,
          TError,
          Awaited<ReturnType<typeof listOffers>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  DefinedUseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListOffers<TData = Awaited<ReturnType<typeof listOffers>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData>> & Pick<
        UndefinedInitialDataOptions<
          Awaited<ReturnType<typeof listOffers>>,
          TError,
          Awaited<ReturnType<typeof listOffers>>
        > , 'initialData'
      >, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
export function useListOffers<TData = Awaited<ReturnType<typeof listOffers>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
  ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> }
/**
 * @summary Предложения банка
 */

export function useListOffers<TData = Awaited<ReturnType<typeof listOffers>>, TError = ErrorType<NotFoundResponse>>(
 id: string, options?: { query?:Partial<UseQueryOptions<Awaited<ReturnType<typeof listOffers>>, TError, TData>>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient
 ):  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> } {

  const queryOptions = getListOffersQueryOptions(id,options)

  const query = useQuery(queryOptions, queryClient) as  UseQueryResult<TData, TError> & { queryKey: DataTag<QueryKey, TData, TError> };

  return withQueryKey(query, queryOptions.queryKey);
}






/**
 * APPROVED/COUNTER_OFFER → OFFER_ACCEPTED; договор формируется по выбранному предложению.
 * @summary Принять предложение
 */
export const acceptOffer = (
    id: string,
    offerId: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/offers/${offerId}/accept`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getAcceptOfferMutationKey = () => ['acceptOffer'] as const;

export const getAcceptOfferMutationOptions = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof acceptOffer>>, TError,AcceptOfferMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof acceptOffer>>, TError,AcceptOfferMutationVariables, TContext> => {

const mutationKey = getAcceptOfferMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof acceptOffer>>, AcceptOfferMutationVariables> = (props) => {
          const {id,offerId,data} = props ?? {};

          return  acceptOffer(id,offerId,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type AcceptOfferMutationResult = NonNullable<Awaited<ReturnType<typeof acceptOffer>>>
    export type AcceptOfferMutationBody = BodyType<VersionedCommand>
    export type AcceptOfferMutationError = ErrorType<NotFoundResponse | ConflictResponse>
    export type AcceptOfferMutationVariables = {id: string;offerId: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Принять предложение
 */
export const useAcceptOffer = <TError = ErrorType<NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof acceptOffer>>, TError,AcceptOfferMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof acceptOffer>>,
        TError,
        AcceptOfferMutationVariables,
        TContext
      > => {
      return useMutation(getAcceptOfferMutationOptions(options), queryClient);
    }
    /**
 * APPROVED/COUNTER_OFFER → OFFER_DECLINED.
 * @summary Отказаться от предложений
 */
export const declineOffers = (
    id: string,
    versionedCommand: BodyType<VersionedCommand>,
 options?: SecondParameter<typeof apiRequest>,signal?: AbortSignal
) => {


      return apiRequest<Application>(
      {url: `/applications/${id}/offers/decline`, method: 'POST',
      headers: {'Content-Type': 'application/json', },
      data: versionedCommand, signal
    },
      options);
    }




export const getDeclineOffersMutationKey = () => ['declineOffers'] as const;

export const getDeclineOffersMutationOptions = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof declineOffers>>, TError,DeclineOffersMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
): UseMutationOptions<Awaited<ReturnType<typeof declineOffers>>, TError,DeclineOffersMutationVariables, TContext> => {

const mutationKey = getDeclineOffersMutationKey();
const {mutation: mutationOptions, request: requestOptions} = options ?
      options.mutation && 'mutationKey' in options.mutation && options.mutation.mutationKey ?
      options
      : {...options, mutation: {...options.mutation, mutationKey}}
      : {mutation: { mutationKey, }, request: undefined};




      const mutationFn: MutationFunction<Awaited<ReturnType<typeof declineOffers>>, DeclineOffersMutationVariables> = (props) => {
          const {id,data} = props ?? {};

          return  declineOffers(id,data,requestOptions)
        }






  return  { mutationFn, ...mutationOptions }}

    export type DeclineOffersMutationResult = NonNullable<Awaited<ReturnType<typeof declineOffers>>>
    export type DeclineOffersMutationBody = BodyType<VersionedCommand>
    export type DeclineOffersMutationError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>
    export type DeclineOffersMutationVariables = {id: string;data: BodyType<VersionedCommand>}

    /**
 * @summary Отказаться от предложений
 */
export const useDeclineOffers = <TError = ErrorType<ForbiddenResponse | NotFoundResponse | ConflictResponse>,
    TContext = unknown>(options?: { mutation?:UseMutationOptions<Awaited<ReturnType<typeof declineOffers>>, TError,DeclineOffersMutationVariables, TContext>, request?: SecondParameter<typeof apiRequest>}
 , queryClient?: QueryClient): UseMutationResult<
        Awaited<ReturnType<typeof declineOffers>>,
        TError,
        DeclineOffersMutationVariables,
        TContext
      > => {
      return useMutation(getDeclineOffersMutationOptions(options), queryClient);
    }
