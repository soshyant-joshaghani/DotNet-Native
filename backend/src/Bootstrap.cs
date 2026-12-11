using DotnetNative.Core.Cache;
using DotnetNative.Core.Config;
using DotnetNative.Core.Db;
using DotnetNative.Core.Errors;
using DotnetNative.Core.Health;
using DotnetNative.Core.Http;
using DotnetNative.Core.Jobs;
using DotnetNative.Core.OpenApi;
using DotnetNative.Core.RateLimit;
using DotnetNative.Core.Security;
using DotnetNative.Modules.Apps.Sample;
using DotnetNative.Modules.Base.Auth;
using DotnetNative.Modules.Base.Users;
using DotnetNative.Modules.Sys;
using Microsoft.AspNetCore.Cors.Infrastructure;
using Microsoft.AspNetCore.Http.Json;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;

namespace DotnetNative;

public static class Bootstrap
{
    public static IServiceCollection AddFoxg(this IServiceCollection services)
    {
        services.AddSingleton(sp => Settings.From(sp.GetRequiredService<IConfiguration>()));
        services.ConfigureHttpJsonOptions(o => Json.Configure(o.SerializerOptions));
        services.Configure<RouteHandlerOptions>(o => o.ThrowOnBadRequest = true);
        // Scopes carry the request id onto each log line.
        services.AddLogging(logging => logging.AddSimpleConsole(o => o.IncludeScopes = true));

        services.AddCors();
        services.AddOptions<CorsOptions>().Configure<Settings>((cors, settings) =>
            cors.AddDefaultPolicy(p => p
                .WithOrigins([.. settings.AllCorsOrigins])
                .AllowCredentials()
                .AllowAnyMethod()
                .AllowAnyHeader()
                .WithExposedHeaders(RequestId.Header)));

        services.AddSingleton(sp => new RedisConnection(sp.GetRequiredService<Settings>()));
        services.AddSingleton<ICache, RedisCache>();
        services.AddSingleton<IJobQueue, RedisJobQueue>();
        services.AddSingleton(TimeProvider.System);
        services.AddSingleton<IRateLimiter, RedisRateLimiter>();
        services.AddSingleton<JwtTokenService>();

        services.AddDbContext<AppDbContext>((sp, o) => o.UseNpgsql(sp.GetRequiredService<Settings>().ConnectionString));
        services.AddHostedService<DbMigrationService>();
        services.AddScoped<IUserRepository, EfUserRepository>();
        services.AddScoped<INoteRepository, EfNoteRepository>();

        services.AddScoped<IHealthProbe, DatabaseProbe>();
        services.AddScoped<IHealthProbe, RedisProbe>();
        services.AddScoped<IHealthProbe, WorkerProbe>();
        services.AddScoped<HealthService>();

        services.AddScoped<AuthService>();
        services.AddScoped<UserService>();
        services.AddScoped<NoteService>();
        services.AddHostedService<SuperuserSeeder>();

        return services.AddFoxgOpenApi();
    }

    public static WebApplication UseFoxg(this WebApplication app)
    {
        var settings = app.Services.GetRequiredService<Settings>();
        settings.EnsureSecure();

        // First, so every later middleware sees the real caller address (TRUSTED_PROXY_HOPS).
        app.UseTrustedForwarding(settings);
        app.UseMiddleware<RequestIdMiddleware>();
        app.UseMiddleware<ErrorHandlingMiddleware>();
        app.UseCors();
        app.UseMiddleware<AuthMiddleware>();

        if (settings.ApiDocsEnabled)
        {
            app.MapFoxgOpenApi(settings);
            app.MapDocs(settings);
        }

        var api = app.MapGroup(settings.ApiV1Str).AddEndpointFilter<EnvelopeFilter>();
        api.MapSystem();
        if (settings.IsLocal) api.MapPrivate();
        api.MapAuth();
        api.MapUsers();
        api.MapSample();

        return app;
    }
}
