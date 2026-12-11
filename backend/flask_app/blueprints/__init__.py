"""Blueprint registry. Order matches the previous router registration."""


def register(app):
    from flask_app.blueprints import body_preview, auth, users, foods, meal_logs, ai_scan, recipes, nutrition, subscriptions, support, community, integrations, adventure, coaching, personalization, cloud_nutrition, training, push, internal, billing_webhook, social, communities, events, challenges, activities, health, accuracy, coach_clients, medicine, classes, health_sync, outdoors, watch, experts, family, glucose, launch
    from flask_app import before_each
    from services.family import adults_only
    if not getattr(social.bp, 'trackcal_adults_only', False):   # once per process: blueprints are module-level
        for adult_area in (social, communities, events, challenges, experts, coaching, coach_clients):   # child profiles are refused here (Phase 17)
            before_each(adult_area.bp, adults_only); adult_area.bp.trackcal_adults_only = True
    app.register_blueprint(auth.bp)
    app.register_blueprint(activities.bp)
    app.register_blueprint(health.bp)
    app.register_blueprint(users.bp)
    app.register_blueprint(foods.bp)
    app.register_blueprint(meal_logs.bp)
    app.register_blueprint(ai_scan.bp)
    app.register_blueprint(recipes.bp)
    app.register_blueprint(nutrition.bp)
    app.register_blueprint(subscriptions.bp)
    app.register_blueprint(support.bp)
    app.register_blueprint(community.bp)
    app.register_blueprint(integrations.bp)
    app.register_blueprint(adventure.bp)
    app.register_blueprint(coaching.bp)
    app.register_blueprint(personalization.bp)
    app.register_blueprint(cloud_nutrition.bp)
    app.register_blueprint(training.bp)
    app.register_blueprint(push.bp)
    app.register_blueprint(internal.bp)
    app.register_blueprint(billing_webhook.bp)
    app.register_blueprint(social.bp)
    app.register_blueprint(communities.bp)
    app.register_blueprint(accuracy.bp)
    app.register_blueprint(coach_clients.bp)
    app.register_blueprint(experts.bp)
    app.register_blueprint(family.bp)
    app.register_blueprint(medicine.bp)
    app.register_blueprint(classes.bp)
    app.register_blueprint(health_sync.bp)
    app.register_blueprint(glucose.bp)
    app.register_blueprint(launch.bp)
    app.register_blueprint(outdoors.bp)
    app.register_blueprint(watch.bp)
    app.register_blueprint(events.bp)
    app.register_blueprint(challenges.bp)
    app.register_blueprint(body_preview.bp)
    from flask_app import web_gateway  # browser routes under /api/* (cookie sessions -> /api/v1)
    app.register_blueprint(web_gateway.bp)
