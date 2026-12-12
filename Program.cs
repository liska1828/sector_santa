// using System.Collections.Concurrent;

// var builder = WebApplication.CreateBuilder(args);
// var app = builder.Build();

// app.UseDefaultFiles();
// app.UseStaticFiles();

// const int MaxPlayers = 4;

// // Зберігання зареєстрованих учасників
// var players = new ConcurrentDictionary<string, PlayerRecord>(StringComparer.OrdinalIgnoreCase);
// var registrationLock = new object();
// bool pairsGenerated = false;

// // 1. Статус гри (опитується кожні 2 секунди для автооновлення екранів)
// app.MapGet("/api/status", () =>
// {
//     var list = players.Values
//         .OrderBy(p => p.Order)
//         .Select(p => new
//         {
//             name = p.Name,
//             claimed = p.Claimed
//         })
//         .ToList();

//     return Results.Ok(new
//     {
//         maxPlayers = MaxPlayers,
//         registeredCount = list.Count,
//         allReady = list.Count >= MaxPlayers,
//         players = list
//     });
// });

// // 2. Реєстрація учасника (Ім'я + 10 комірок вішліста)
// app.MapPost("/api/register", (RegisterRequest req) =>
// {
//     var name = req.Name?.Trim() ?? "";
//     if (string.IsNullOrWhiteSpace(name))
//         return Results.BadRequest(new { error = "Впиши своє ім'я!" });

//     var validItems = (req.Wishlist ?? [])
//         .Where(w => !string.IsNullOrWhiteSpace(w.Title) || !string.IsNullOrWhiteSpace(w.Url))
//         .Select(w => new WishItem(
//             string.IsNullOrWhiteSpace(w.Title) ? "Подарунок за посиланням" : w.Title.Trim(),
//             NormalizeUrl(w.Url)
//         ))
//         .Take(10)
//         .ToList();

//     if (validItems.Count == 0)
//         return Results.BadRequest(new { error = "Заповни хоча б одну комірку бажань!" });

//     lock (registrationLock)
//     {
//         if (players.Count >= MaxPlayers)
//             return Results.BadRequest(new { error = "Усі 4 місця вже зайняті!" });

//         if (players.ContainsKey(name))
//             return Results.BadRequest(new { error = $"Ім'я «{name}» вже зайняте! Додай прізвище або нік." });

//         players[name] = new PlayerRecord(name, validItems, players.Count);

//         // Щойно зареєструвався 4-й учасник — генеруємо валідний цикл без перетинів
//         if (players.Count == MaxPlayers && !pairsGenerated)
//         {
//             var shuffled = players.Values.OrderBy(_ => Random.Shared.Next()).ToList();
//             for (int i = 0; i < shuffled.Count; i++)
//             {
//                 shuffled[i].TargetName = shuffled[(i + 1) % shuffled.Count].Name;
//             }
//             pairsGenerated = true;
//         }
//     }

//     return Results.Ok(new { name });
// });

// // 3. Жеребкування (вибір свого імені зі списку)
// app.MapPost("/api/draw", (DrawRequest req) =>
// {
//     if (!pairsGenerated)
//         return Results.BadRequest(new { error = "Ще не всі 4 учасники заповнили вішлісти!" });

//     var name = req.Name?.Trim() ?? "";
//     if (!players.TryGetValue(name, out var record))
//         return Results.BadRequest(new { error = "Учасника не знайдено." });

//     lock (record)
//     {
//         if (record.Claimed)
//             return Results.BadRequest(new { error = $"Для імені «{record.Name}» вже витягнули підопічного!" });

//         record.Claimed = true;
//     }

//     var target = players[record.TargetName!];

//     return Results.Ok(new
//     {
//         name = record.Name,
//         target = target.Name,
//         wishlist = target.Wishlist
//     });
// });

// static string NormalizeUrl(string? url)
// {
//     if (string.IsNullOrWhiteSpace(url)) return "";
//     var trimmed = url.Trim();
//     if (!trimmed.StartsWith("http://", StringComparison.OrdinalIgnoreCase) &&
//         !trimmed.StartsWith("https://", StringComparison.OrdinalIgnoreCase))
//     {
//         return "https://" + trimmed;
//     }
//     return trimmed;
// }

// app.Run();

// record WishItem(string Title, string Url);
// record RegisterRequest(string Name, List<WishItem>? Wishlist);
// record DrawRequest(string Name);

// class PlayerRecord(string name, List<WishItem> wishlist, int order)
// {
//     public string Name { get; } = name;
//     public List<WishItem> Wishlist { get; } = wishlist;
//     public int Order { get; } = order;
//     public string? TargetName { get; set; }
//     public bool Claimed { get; set; }
// }